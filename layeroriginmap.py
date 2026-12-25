"""Local-first project analysis and CLI."""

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

    def mark(v, p, source):
        if isinstance(v, dict) and v:
            for k, x in sorted(v.items()):
                mark(x, ptr(p, k), source)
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
            mark(v, p, source)

    for r in rows(data, "layers"):
        k = r["id"]
        config = r["config"]
        if not isinstance(k, str) or not k or k in seen or not isinstance(config, dict):
            raise ValueError("invalid layer")
        seen.add(k)
        merge(merged, config, "", k, 0)
    if not seen:
        raise ValueError("need layers")
    return report(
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
    except (ValueError, KeyError, TypeError, OverflowError, OSError) as exc:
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
