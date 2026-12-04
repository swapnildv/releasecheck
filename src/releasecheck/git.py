import subprocess

MAIN_BRANCHES = ("master", "main")


class GitError(Exception):
    pass


def _git(cwd, *args):
    try:
        result = subprocess.run(
            ["git", *args], cwd=cwd, capture_output=True, check=True,
            encoding="utf-8", errors="replace",
        )
    except FileNotFoundError:
        raise GitError("git was not found on your PATH.")
    return result.stdout


def _try_git(cwd, *args):
    try:
        return _git(cwd, *args).strip()
    except subprocess.CalledProcessError:
        return None


def repo_root(cwd):
    root = _try_git(cwd, "rev-parse", "--show-toplevel")
    if not root:
        raise GitError("Not inside a git repository.")
    return root


def _commit_of(root, ref):
    return _try_git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", ref + "^{commit}")


def resolve_base(root, requested=None):
    """An explicit base wins. A feature branch is compared with master (or main).

    On master itself: the previous release tag, then the previous commit.
    Returns (label, sha).
    """
    if requested:
        sha = _commit_of(root, requested)
        if not sha:
            raise GitError(f"Unknown git reference: {requested}")
        return requested, sha

    if _try_git(root, "rev-parse", "--abbrev-ref", "HEAD") not in MAIN_BRANCHES:
        # The remote-tracking copy comes first because a local master is often out of date.
        for name in MAIN_BRANCHES:
            for label, ref in ((f"origin/{name}", f"refs/remotes/origin/{name}"),
                               (name, f"refs/heads/{name}")):
                sha = _commit_of(root, ref)
                if sha:
                    return label, sha

    tag = _try_git(root, "describe", "--tags", "--abbrev=0", "HEAD^")
    label = tag or "HEAD~1"
    sha = _commit_of(root, f"refs/tags/{tag}" if tag else label)
    if not sha:
        raise GitError("Nothing to compare with. Pass --base <ref>.")
    return label, sha


def collect_changes(root, requested_base=None):
    label, sha = resolve_base(root, requested_base)
    # --no-renames lists both old and new paths, so moving code out of an area is still reported.
    parts = [p for p in _git(root, "diff", "--name-status", "-z", "--no-renames",
                             f"{sha}...HEAD", "--").split("\0") if p]
    log = _git(root, "log", "--format=%h%x09%s", f"{sha}..HEAD", "--").strip()
    return {
        "base": label,
        "head": _try_git(root, "rev-parse", "--abbrev-ref", "HEAD"),
        "files": [{"status": s, "path": p} for s, p in zip(parts[::2], parts[1::2])],
        "commits": [dict(zip(("hash", "subject"), line.split("\t", 1)))
                    for line in log.split("\n") if line],
        "uncommitted": bool(_try_git(root, "status", "--porcelain")),
    }
