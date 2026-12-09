# MatrixJUnit

Find missing tests and inconsistent outcomes across CI matrix jobs using JUnit XML.

A green matrix can hide a test that was silently omitted on one platform. MatrixJUnit compares individual test identities across two or more environments, distinguishing missing tests, skips, failures and errors. It works offline and has no runtime dependencies.

**Status:** 0.1.0 preview. Python 3.10+. The initial implementation was AI-assisted; review before production use. PyPI publication is not yet confirmed.

## Install from source

```sh
python -m pip install .
```

## Quick start

```sh
matrixjunit linux=examples/linux.xml windows=examples/windows.xml mac=examples/macos.xml --fail-on missing --fail-on inconsistent
```

```text
3 tests across 3 environments; missing=1, inconsistent=1, failed=1
["Demo", "test_api"]: linux=passed, windows=failure, mac=passed
["Demo", "test_export"]: linux=passed, windows=missing, mac=passed
```

The sample exits 1 because both gates detect a problem. Without a gate the command reports findings and exits 0. Invalid input exits 2.

### JSON and shards

```sh
matrixjunit linux=examples/linux.xml windows=examples/windows.xml --format json
matrixjunit linux=shard1.xml linux=shard2.xml windows=windows.xml
```

Repeated environment labels combine disjoint shards; duplicate test identities are rejected, not silently overwritten. Provide all expected jobs and shards explicitly.

### Python API

```python
from matrixjunit import compare, read_report

reports = {
    "linux": read_report("examples/linux.xml"),
    "windows": read_report("examples/windows.xml"),
}
for row in compare(reports):
    if row.missing or row.inconsistent:
        print(row.test, row.outcomes)
```

## Design and limitations

- Identity is the pair (classname, name); when classname is absent, the immediate suite name is used. Duplicate identities are errors. Renamed or differently parameterized tests will appear missing.
- Missing means absent from a supplied environment, not necessarily a bug. Platform-specific tests can be intentional. The tool cannot infer an entirely omitted environment, or missing tests absent from every report.
- Inconsistent means two observed outcomes differ (missing excluded). It does not prove flakiness. Failed means at least one failure or error.
- UTF-8 XML only, including UTF-8 BOM; DTDs/entities are rejected. Each input must contain tests. Limits: 16 MiB and 100,000 tests per file, 64 input files, 500,000 total observations and 100,000 distinct tests. Not a complete XML security sandbox.
- No network, telemetry, writes to reports, or execution of test code. Failure messages, output and properties are not printed. Test identifiers may themselves contain sensitive data; avoid publishing reports with sensitive names.
- Text shows affected rows by default; --all shows all. JSON includes all rows and uses schema_version: 1.

See [documentation](docs/index.md), [contribution guide](CONTRIBUTING.md), [roadmap](ROADMAP.md) and [security policy](SECURITY.md). An example GitHub Actions matrix is in [examples/github-actions.yml](examples/github-actions.yml).

## Development

```sh
python -m pip install -e . pytest
python -m pytest -q
```

MatrixJUnit is licensed under the [MIT License](LICENSE).
