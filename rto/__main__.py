"""Run: python -m rto --config config.json --commands commands.jsonl --output results.json"""

import argparse
import json
from decimal import InvalidOperation
from pathlib import Path

from .engine import Engine, RuleError


def main() -> int:
    parser = argparse.ArgumentParser(description="PS-077 command-file RTO engine")
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--commands", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    engine = Engine(json.loads(args.config.read_text(encoding="utf-8")))
    results = []
    for line_number, line in enumerate(args.commands.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        try:
            results.append(engine.execute(json.loads(line)))
        except (ValueError, KeyError, TypeError, InvalidOperation) as exc:
            parser.error(f"command line {line_number}: {exc}")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Processed {len(results)} commands; wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
