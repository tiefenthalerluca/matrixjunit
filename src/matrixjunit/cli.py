"""Command line interface for MatrixJUnit."""
import argparse
import json
import re
import sys
from dataclasses import asdict

from . import __version__
from .core import InputError, compare, read_report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("reports", nargs="+", metavar="ENV=REPORT.xml",
                        help="repeat an environment for disjoint shards")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument("--fail-on", action="append", default=[],
                        choices=("missing", "inconsistent", "failed"),
                        help="repeat to enable multiple CI gates")
    parser.add_argument("--all", action="store_true", help="include unchanged rows in text")
    args = parser.parse_args(argv)
    reports = {}
    try:
        if len(args.reports) > 64:
            raise InputError("at most 64 report files are supported")
        for spec in args.reports:
            label, sep, path = spec.partition("=")
            if not sep or not path or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", label):
                raise InputError("expected ENV=REPORT.xml with a simple environment label")
            try:
                report = read_report(path)
            except InputError as exc:
                raise InputError(f"{label}: {exc}") from None
            merged = reports.setdefault(label, {})
            if merged.keys() & report.keys():
                raise InputError(f"{label}: duplicate identity across shards")
            merged.update(report)
            if len(merged) > 100_000:
                raise InputError("environment exceeds test count limit")
            if sum(map(len, reports.values())) > 500_000:
                raise InputError("matrix exceeds total observation limit")
        rows = compare(reports)
    except InputError as exc:
        print(f"matrixjunit: {exc}", file=sys.stderr)
        return 2
    counts = {flag: sum(getattr(row, flag) for row in rows)
              for flag in ("missing", "inconsistent", "failed")}
    if args.format == "json":
        print(json.dumps({"schema_version": 1, "environments": list(reports),
                          "counts": counts, "tests": [asdict(row) for row in rows]},
                         ensure_ascii=True))
    else:
        print(f"{len(rows)} tests across {len(reports)} environments; "
              + ", ".join(f"{k}={v}" for k, v in counts.items()))
        for row in rows:
            if args.all or row.missing or row.inconsistent or row.failed:
                # JSON quoting escapes terminal controls in untrusted test names.
                name = json.dumps([row.test.classname, row.test.name], ensure_ascii=True)
                print(name + ": " + ", ".join(f"{k}={v}" for k, v in
                                               zip(reports, row.outcomes)))
    return int(any(counts[flag] for flag in args.fail_on))
