"""Show where each effective configuration leaf came from."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "LayerOriginMap"
TAGLINE = "Show where each effective configuration leaf came from."


def _origin_errors(expected, origins, layers):
    """Check source identity independently of allowed configuration value types."""
    import re

    if not isinstance(expected, dict) or not expected:
        raise ValueError("expected_origins must be a nonempty object")
    for path, layer in sorted(expected.items()):
        if (
            not isinstance(path, str)
            or not path.startswith("/")
            or re.search(r"~(?![01])", path)
            or not isinstance(layer, str)
            or layer not in layers
        ):
            raise ValueError("origin rules require a JSON Pointer and a declared layer")
        if origins.get(path) != layer:
            yield {
                "path": path,
                "expected": layer,
                "actual": origins.get(path),
                "reason": "wrong_origin" if path in origins else "missing_leaf",
            }


def analyze(data, base_dir):
    merged = {}
    origins = {}
    changes = []
    conflicts = []
    seen = set()
    allow = data.get("allow_type_changes", False)
    if not isinstance(allow, bool):
        raise ValueError("invalid policy")

    def ptr(p, k):
        return p + "/" + k.replace("~", "~0").replace("/", "~1")

    def tag(v):
        return type(v).__name__

    def mark(v, p, source, depth):
        if depth > 60:
            raise ValueError("nesting limit")
        if isinstance(v, dict) and v:
            for k, x in sorted(v.items()):
                mark(x, ptr(p, k), source, depth + 1)
        else:
            origins[p] = source

    def merge(dst, src, path, source, depth):
        if depth > 60:
            raise ValueError("nesting limit")
        for k, v in sorted(src.items()):
            p = ptr(path, k)
            if k in dst and isinstance(dst[k], dict) and isinstance(v, dict):
                if not dst[k] and v:
                    origins.pop(p, None)
                merge(dst[k], v, p, source, depth + 1)
                continue
            if k in dst:
                a = dst[k]
                changes.append(
                    {"path": p, "source": source, "before_type": tag(a), "after_type": tag(v)}
                )
                if type(a) is not type(v):
                    conflicts.append(p)
                for x in list(origins):
                    if x == p or x.startswith(p + "/"):
                        del origins[x]
            dst[k] = json.loads(json.dumps(v, allow_nan=False))
            mark(v, p, source, depth + 1)

    for r in rows(data, "layers"):
        k = r["id"]
        config = r["config"]
        if not isinstance(k, str) or not k or k in seen or not isinstance(config, dict):
            raise ValueError("invalid layer")
        seen.add(k)
        merge(merged, config, "", k, 0)
    if not seen:
        raise ValueError("need layers")
    result = report(
        allow or not conflicts,
        {
            "layers": len(seen),
            "effective_leaves": len(origins),
            "overrides": len(changes),
            "type_conflicts": len(conflicts),
        },
        {
            "merged": merged,
            "origins": dict(sorted(origins.items())),
            "overrides": changes,
            "conflicts": conflicts,
        },
    )

    if "expected_origins" in data:
        errors = list(_origin_errors(data["expected_origins"], origins, seen))
        result["details"]["origin_errors"] = errors
        result["summary"]["origin_violations"] = len(errors)
        result["ok"] = result["ok"] and not errors
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
