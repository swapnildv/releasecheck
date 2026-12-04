from html import escape

STATUS = {"A": "added", "M": "modified", "D": "deleted", "T": "type changed"}

CSS = """
  :root { color-scheme: light dark; }
  body { font: 15px/1.5 system-ui, sans-serif; max-width: 820px; margin: 2rem auto; padding: 0 1rem; }
  .card { border: 1px solid #8884; border-left: 6px solid #888; border-radius: 6px; padding: 0 1rem 1rem; margin: 1rem 0; }
  .high { border-left-color: #d33; } .medium { border-left-color: #e90; } .low { border-left-color: #3a3; }
  em { font-size: .8rem; font-style: normal; opacity: .7; }
  label { display: block; margin: .25rem 0; }
  .files { list-style: none; padding: 0; } .files span { opacity: .6; display: inline-block; min-width: 6rem; }
  code { overflow-wrap: anywhere; }
  .warn { background: #e9002222; border-radius: 6px; padding: .5rem 1rem; }
"""


def _e(value):
    return escape(str(value), quote=True)


def _file_list(files):
    items = "".join(
        f'<li><span>{_e(STATUS.get(f["status"], f["status"]))}</span> <code>{_e(f["path"])}</code></li>'
        for f in files
    )
    return f'<ul class="files">{items}</ul>'


def _area_card(area):
    owner = f"<p>Owner: {_e(area['owner'])}</p>" if area["owner"] else ""
    if area["check"]:
        boxes = "".join(f'<label><input type="checkbox"> {_e(c)}</label>' for c in area["check"])
        checks = f"<h3>Please test</h3>{boxes}"
    else:
        checks = "<p>No checks listed for this area.</p>"
    return f"""
<section class="card {_e(area['risk'])}">
  <h2>{_e(area['name'])} <em>{_e(area['risk'])} risk</em></h2>
  {owner}
  {checks}
  <details><summary>{len(area['files'])} changed file(s)</summary>{_file_list(area['files'])}</details>
</section>"""


def render_html(report):
    areas = "".join(_area_card(a) for a in report["areas"]) or "<p>No mapped areas were affected.</p>"
    warning = ('<p class="warn">You have uncommitted changes. They are not in this report.</p>'
               if report["uncommitted"] else "")
    unmapped = (f'<section class="card medium"><h2>Unmapped files, review by hand</h2>'
                f'{_file_list(report["unmapped"])}</section>' if report["unmapped"] else "")
    commits = "".join(f"<li><code>{_e(c['hash'])}</code> {_e(c.get('subject', ''))}</li>"
                      for c in report["commits"])
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Release check</title>
<style>{CSS}</style>
</head>
<body>
<h1>Release check</h1>
<p><code>{_e(report["base"])}</code> &rarr; <code>{_e(report["head"])}</code>:
{len(report["commits"])} commit(s), {report["total_count"]} file(s) changed, {report["ignored_count"]} ignored, {len(report["areas"])} area(s) affected.</p>
{warning}
{areas}
{unmapped}
<details><summary>Commits</summary><ul>{commits}</ul></details>
<p><em>Based on file paths only. Indirect effects can be missed, so this does not prove a release is safe.</em></p>
</body>
</html>"""
