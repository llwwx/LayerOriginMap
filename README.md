<div align="center">

<img src="assets/banner.svg" alt="LayerOriginMap · The local timeout overrides the base value and breaks the origin policy" width="100%">

**Trace each merged configuration leaf to its source layer and catch unexpected overrides even when types match.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/LayerOriginMap/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

The timeout is still an integer. Who changed it? [Inspect a leaf](demo/index.html) to see the effective value, source policy and replacements at its path.

[Open the desktop preview](assets/browser.png)

## One minute · A valid timeout came from the wrong layer

Local config changes the timeout from 5 to 10. The type still matches, but `"expected_origins":{"/model/timeout":"base"}` requires the base layer to own it. Try **Origin policy** in the [demo](demo/index.html).

Run from the checkout with Python 3.11+. No install needed.

```bash
python layeroriginmap.py examples/origin_policy.json --json
```

[Input](examples/origin_policy.json) · [Full report](examples/origin_policy.report.json) · Exit `1` · `details.origin_errors`

```json
[{"path": "/model/timeout", "expected": "base", "actual": "local", "reason": "wrong_origin"}]
```

Use a nonempty mapping from exact leaf pointers to declared layer IDs. Escape `/` as `~1` and `~` as `~0`. Arrays and empty objects are atomic leaves. A missing leaf and an unexpected origin have distinct reasons. The last writer owns a replaced value even if the value is identical. Allowing type changes never disables source checks.

<img src="assets/demo.svg" alt="origin_policy.json · LayerOriginMap terminal output and exit 1" width="100%">

## Why LayerOriginMap?

- A local override changes type.
- An array is replaced wholesale.
- A null value survives the merge.

<img src="assets/concept.svg" alt="The local timeout overrides the base value and breaks the origin policy" width="100%">

Both `/flags` and `/model/timeout` change. Only the timeout must still come from **base**, so the report records one origin violation and zero type conflicts.

## Quick start

Open [demo/index.html](demo/index.html) locally in your browser. Select either fixture or edit the input.

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python layeroriginmap.py examples/clean.json
python -m pip install .
layeroriginmap examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
layeroriginmap examples/flagged.json
```

## How it works

Read layers from lowest to highest priority. Merge two objects recursively. Otherwise the higher layer replaces the entire value, including an array or `null`. A `null` value keeps the key present. The report records override paths and the source of each final leaf.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from layeroriginmap import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["layers"][1]["config"]["model"]["timeout"] = "10"
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "layers": 2,
  "effective_leaves": 3,
  "overrides": 2,
  "type_conflicts": 1
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
layeroriginmap examples/clean.json --json > report.json
```

## Input and output

Provide a nonempty `layers` list. Each entry pairs a unique nonempty string `id` with a `config` object. Object paths can extend up to 60 levels below the root. Type changes such as `1` to `1.0` fail by default. Setting `allow_type_changes` to `true` keeps them in the report without failing that check.

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `layers` | array (2) | array (2) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `layers` | `2` | `2` |
| `effective_leaves` | `3` | `2` |
| `overrides` | `2` | `1` |
| `type_conflicts` | `0` | `1` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
layeroriginmap [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

Redact inputs first because `details.merged` contains raw values. Compare these merge rules with those of your application before applying the results to YAML, Helm or Hydra configurations.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
