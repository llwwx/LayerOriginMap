<div align="center">

<img src="assets/banner.svg" alt="LayerOriginMap · Show where each effective configuration leaf came from." width="100%">

**Show where each effective configuration leaf came from.**

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/LayerOriginMap/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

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

## Why LayerOriginMap?

- A local override changes type.
- An array is replaced wholesale.
- A null value survives the merge.

<img src="assets/concept.svg" alt="Compare clean and flagged examples · type_conflicts" width="100%">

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

<img src="assets/demo.svg" alt="LayerOriginMap terminal output for both fixtures, exit codes 0 and 1" width="100%">

## How it works

Merge explicit JSON objects in precedence order, recursively merge object/object pairs, replace arrays and primitives atomically. Track winning source and all override paths; flag type changes and report final leaf provenance.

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

layers [{id,config:object}] ordered low to high priority; allow_type_changes bool optional (default false). Objects recursively merged; null is an ordinary value, not delete.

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

Defined merge semantics only, not universal behavior of YAML/Helm/Hydra. Final config includes raw values: use redacted data.

## Development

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
