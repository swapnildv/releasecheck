<p align="center"><img src="docs/logo.svg" width="96" alt="releasecheck logo"></p>

<h1 align="center">releasecheck</h1>

<p align="center"><b>Know what to test before you release.</b><br>
<a href="https://swapnildv.github.io/releasecheck/">Website</a> ·
<a href="https://github.com/swapnildv/releasecheck/issues">Issues</a> ·
built by <a href="https://github.com/swapnildv">@swapnildv</a></p>


See which **business features** a release touches and **what to test**, in a report in your browser.

Runs entirely on your machine. No server to host, no account, no AI.

## Quick start

Requires Python 3.9+ and git.

```bash
pipx install git+https://github.com/swapnildv/releasecheck.git
releasecheck init   # creates releasecheck.yml
# edit the file to match your project
releasecheck        # opens the report
```

## Configuration

```yaml
areas:
  checkout:
    paths: ["src/payments/**", "src/cart/**"]
    owner: payments-team
    risk: high        # high, medium (default) or low
    check:
      - Pay with a saved card
      - Apply a discount code
ignore: ["**/*.md"]
```

## What gets compared

| You are on | Compared with |
|---|---|
| A feature branch | `origin/master`, else `master` (then the same for `main`) |
| `master` or `main` | The previous tag, or the previous commit if there is none |

Only committed changes are included. Run `git fetch` first for an up-to-date comparison.
Use `--base` to choose: `releasecheck --base v1.4.0`.

## Options

| Option | Meaning |
|---|---|
| `--base <ref>` | Tag, branch or commit to compare with |
| `--port <number>` | Port for the local report |
| `--no-open` | Don't open the browser |
| `--output <file>` | Save the report as HTML instead of serving it |

## Limits

- Matching uses file paths only, so indirect effects can be missed.
- The report is only as good as your map.
- Checkboxes are not saved.

It does not prove a release is safe.

## License

MIT
