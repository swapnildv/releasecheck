import argparse
import os
import sys
import webbrowser
from pathlib import Path

from .analyze import analyze
from .config import ConfigError, init_config, load_config
from .git import GitError, collect_changes, repo_root
from .render import render_html
from .server import make_server


def _parser():
    parser = argparse.ArgumentParser(
        prog="releasecheck", description="See what a release touches and what to test.")
    parser.add_argument("command", nargs="?", choices=["init"], help="create a starter releasecheck.yml")
    parser.add_argument("--base", help="tag, branch or commit to compare with "
                        "(default: master/main; on master, the previous tag)")
    parser.add_argument("--port", type=int, default=0, help="report port (default: any free port)")
    parser.add_argument("--no-open", action="store_true", help="do not open the browser")
    parser.add_argument("--output", help="write the HTML report to a file instead of serving it")
    return parser


def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        root = repo_root(os.getcwd())
        if args.command == "init":
            print(f"Created {init_config(root)}")
            return 0

        config = load_config(root)
        changes = collect_changes(root, args.base)
        report = {**changes, **analyze(changes["files"], config)}
        html = render_html(report)
        print(f"{report['base']} -> {report['head']}: {len(report['areas'])} area(s) affected, "
              f"{len(report['unmapped'])} unmapped file(s)")

        if args.output:
            Path(args.output).write_text(html, encoding="utf-8", errors="replace")
            print(f"Report written to {args.output}")
            return 0

        server = make_server(html, args.port)
        url = f"http://127.0.0.1:{server.server_address[1]}/"
        print(f"Report: {url}\nPress Ctrl+C to stop.", flush=True)
        if not args.no_open:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
        return 0
    except (GitError, ConfigError, OSError, OverflowError) as error:
        print(f"releasecheck: {error}", file=sys.stderr)
        return 1
