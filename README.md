# LayerOriginMap

**Show where each effective configuration leaf came from.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Interactive local demo

Open [demo/index.html](demo/index.html) in a browser and analyze redacted JSON locally. The browser uses ASCII path/key ordering, does not distinguish integral float literals from integers, and is intended for preview only. Use the Python CLI for the full contract.

![Actual browser demo](assets/browser.png)

## Why

Merge explicit JSON objects in precedence order, recursively merge object/object pairs, replace arrays and primitives atomically. Track winning source and all override paths; flag type changes and report final leaf provenance.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
layeroriginmap examples/clean.json
layeroriginmap examples/flagged.json --json
```

Or run without installing: `python layeroriginmap.py examples/clean.json`.

## Input contract

layers [{id,config:object}] ordered low to high priority; allow_type_changes bool optional (default false). Objects recursively merged; null is an ordinary value, not delete. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from layeroriginmap import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
layers: 2
effective_leaves: 3
overrides: 2
type_conflicts: 0
exit: 0
```
### Flagged fixture

```text
layers: 2
effective_leaves: 2
overrides: 1
type_conflicts: 1
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Limits

Defined merge semantics only, not universal behavior of YAML/Helm/Hydra. Final config includes raw values: use redacted data.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
