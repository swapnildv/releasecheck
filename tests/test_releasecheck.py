import socket
import subprocess
import threading
from http.client import HTTPConnection

import pytest

from releasecheck.analyze import analyze
from releasecheck.config import ConfigError, parse_config
from releasecheck.git import GitError, collect_changes
from releasecheck.render import render_html
from releasecheck.server import make_server

CONFIG = parse_config("""
areas:
  docs-site: { paths: ["site/**"], risk: low }
  checkout: { paths: ["src/{payments,cart}/**"], risk: high, check: ["Pay by card"] }
ignore: ["**/*.md"]
""")


def test_maps_orders_and_keeps_unmapped():
    paths = ["site/a.py", "src/payments/deep/tax.py", "src/util.py", "README.md", "a/b.md"]
    result = analyze([{"status": "M", "path": p} for p in paths], CONFIG)
    assert [a["name"] for a in result["areas"]] == ["checkout", "docs-site"]
    assert [f["path"] for f in result["unmapped"]] == ["src/util.py"]
    assert result["ignored_count"] == 2


@pytest.mark.parametrize("text, message", [
    ("nothing: true", "areas"),
    ("areas: { a: {} }", "paths"),
    ('areas: { a: { paths: ["x"], risk: huge } }', "risk"),
    ("areas: [", "YAML"),
])
def test_rejects_invalid_config(text, message):
    with pytest.raises(ConfigError, match=message):
        parse_config(text)


def test_picks_the_right_base(tmp_path):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    def commit(name):
        (tmp_path / name).write_text(name)
        git("add", ".")
        git("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false",
            "commit", "-m", name)

    git("init")
    git("symbolic-ref", "HEAD", "refs/heads/master")
    commit("one.py")
    git("tag", "--no-sign", "v1")
    commit("two.py")
    git("tag", "--no-sign", "v2")

    on_master = collect_changes(tmp_path)
    assert on_master["base"] == "v1"
    assert [f["path"] for f in on_master["files"]] == ["two.py"]

    git("checkout", "-b", "feature")
    commit("feature.py")
    git("checkout", "master")
    commit("later.py")
    git("checkout", "feature")
    on_branch = collect_changes(tmp_path)
    assert on_branch["base"] == "master"
    assert [f["path"] for f in on_branch["files"]] == ["feature.py"]

    with pytest.raises(GitError, match="Unknown git reference"):
        collect_changes(tmp_path, "--output=x")


def test_escapes_repository_content():
    html = render_html({
        "base": "v1", "head": "main", "areas": [], "uncommitted": False,
        "total_count": 1, "ignored_count": 0,
        "unmapped": [{"status": "A", "path": "<img src=x>"}],
        "commits": [{"hash": "abc", "subject": "<script>alert(1)</script>"}],
    })
    assert "<script>" not in html
    assert "<img" not in html


def test_server_rejects_foreign_hosts():
    server = make_server("<p>ok</p>")
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def status(headers):
        connection = HTTPConnection("127.0.0.1", server.server_address[1], timeout=5)
        connection.request("GET", "/", headers=headers)
        code = connection.getresponse().status
        connection.close()
        return code

    try:
        assert status({}) == 200
        assert status({"Host": "evil.example"}) == 403
    finally:
        server.shutdown()
        server.server_close()


def test_idle_connection_does_not_block_others():
    # Browsers open spare connections and send nothing on them.
    server = make_server("<p>ok</p>")
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]
    idle = socket.create_connection(("127.0.0.1", port))
    try:
        connection = HTTPConnection("127.0.0.1", port, timeout=3)
        connection.request("GET", "/")
        assert connection.getresponse().status == 200
        connection.close()
    finally:
        idle.close()
        server.shutdown()
        server.server_close()
