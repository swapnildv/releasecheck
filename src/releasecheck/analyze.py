from wcmatch import glob

from .config import RISKS

# FORCEUNIX keeps matching case-sensitive everywhere; git always reports "/" paths.
FLAGS = glob.GLOBSTAR | glob.DOTGLOB | glob.BRACE | glob.FORCEUNIX


def _matches(path, patterns):
    return bool(patterns) and glob.globmatch(path, patterns, flags=FLAGS)


def analyze(files, config):
    relevant = [f for f in files if not _matches(f["path"], config["ignore"])]
    areas = []
    for area in config["areas"]:
        matched = [f for f in relevant if _matches(f["path"], area["paths"])]
        if matched:
            areas.append({**area, "files": matched})
    areas.sort(key=lambda a: (RISKS.index(a["risk"]), a["name"]))

    mapped = {f["path"] for a in areas for f in a["files"]}
    return {
        "areas": areas,
        "unmapped": [f for f in relevant if f["path"] not in mapped],
        "ignored_count": len(files) - len(relevant),
        "total_count": len(files),
    }
