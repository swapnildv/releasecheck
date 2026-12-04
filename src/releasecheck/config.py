from pathlib import Path

import yaml

CONFIG_NAME = "releasecheck.yml"
RISKS = ("high", "medium", "low")

STARTER = """# Map folders to the business features they affect.
# Patterns are relative to the repository root.
areas:
  checkout:
    paths: ["src/payments/**", "src/cart/**"]
    owner: payments-team
    risk: high        # high, medium or low
    check:
      - Pay with a saved card
      - Apply a discount code

# Changes that never need review.
ignore: ["**/*.md"]
"""


class ConfigError(Exception):
    pass


def _is_string_list(value):
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def parse_config(text):
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError as error:
        raise ConfigError(f"{CONFIG_NAME} is not valid YAML: {error}")
    if not isinstance(data, dict) or not isinstance(data.get("areas"), dict) or not data["areas"]:
        raise ConfigError(f'{CONFIG_NAME} needs an "areas" section.')

    areas = []
    for name, area in data["areas"].items():
        area = area if isinstance(area, dict) else {}
        paths = area.get("paths")
        if not _is_string_list(paths) or not paths:
            raise ConfigError(f'Area "{name}" needs a list of "paths".')
        check = area.get("check") or []
        if not _is_string_list(check):
            raise ConfigError(f'Area "{name}": "check" must be a list of text.')
        risk = area.get("risk") or "medium"
        if risk not in RISKS:
            raise ConfigError(f'Area "{name}": "risk" must be high, medium or low.')
        areas.append({"name": str(name), "paths": paths, "owner": str(area.get("owner") or ""),
                      "risk": risk, "check": check})

    ignore = data.get("ignore") or []
    if not _is_string_list(ignore):
        raise ConfigError('"ignore" must be a list of patterns.')
    return {"areas": areas, "ignore": ignore}


def load_config(root):
    file = Path(root) / CONFIG_NAME
    if not file.exists():
        raise ConfigError(f'No {CONFIG_NAME} found. Run "releasecheck init" to create one.')
    return parse_config(file.read_text(encoding="utf-8-sig"))


def init_config(root):
    file = Path(root) / CONFIG_NAME
    # "x" refuses to overwrite an existing file.
    with file.open("x", encoding="utf-8") as handle:
        handle.write(STARTER)
    return file
