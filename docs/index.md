---
title: MatrixJUnit documentation
---

# MatrixJUnit

MatrixJUnit is a local CLI and Python library for checking JUnit test parity across CI environments.

## Installation and usage

Clone the repository and run `python -m pip install .`. Python 3.10+ is required. Then run `matrixjunit --help`.

Supply at least two unique environment labels as `ENV=PATH`. Repeat a label for disjoint shards. Labels are limited to letters, digits, underscores, dots and hyphens, 1â64 characters. Quote paths containing spaces. All input paths are read locally.

| Flag | Behavior |
| --- | --- |
| `--all` | Show unchanged rows in text mode |
| `--format json` | Emit all rows, in a versioned JSON object |
| `--fail-on missing` | Exit 1 for any identity absent from a supplied environment |
| `--fail-on inconsistent` | Exit 1 if observed outcomes disagree |
| `--fail-on failed` | Exit 1 for any failure or error |

Repeat `--fail-on` to combine gates. Exit 0 means no selected gate triggered, 1 means a gate triggered, 2 means invalid input. A missing row is not automatically inconsistent. JSON has environment order, counts of flagged rows, and tests with `test.classname`, `test.name`, `outcomes` in that same order.

## Integration advice

Collect one XML file per environment or shard, even when tests fail. Download artifacts in an aggregator job. Enumerate expected environment names explicitly; do not silently glob only successful jobs. Keep the original test job status in your branch protection rules. MatrixJUnit supplements, not replaces, test runners. Start with reporting before enabling gates: platform-specific tests may be expected.

## Worked example: platform-specific tests

A missing test is not automatically a defect. A test may intentionally run only on one operating system, database, or runtime. Start by comparing reports without a gate, inspect the differences, and only then enable the gates your project expects.

Create two small synthetic reports (no real CI data is needed):

```sh
mkdir -p .matrixjunit-demo
cat > .matrixjunit-demo/linux.xml <<'XML'
<testsuite name="demo">
  <testcase classname="example.PaymentTest" name="test_refund" />
  <testcase classname="example.PaymentTest" name="test_linux_only" />
</testsuite>
XML
cat > .matrixjunit-demo/windows.xml <<'XML'
<testsuite name="demo">
  <testcase classname="example.PaymentTest" name="test_refund">
    <failure />
  </testcase>
</testsuite>
XML
```

First run in reporting-only mode (no `--fail-on` flags):

```sh
matrixjunit linux=.matrixjunit-demo/linux.xml windows=.matrixjunit-demo/windows.xml
```

The report shows two identities: `test_refund` is inconsistent (passed on Linux, failed on Windows), while `test_linux_only` is missing from Windows. The latter is **not** marked inconsistent: only one outcome was observed. Reporting-only mode exits `0`, so you can review platform-specific differences without failing CI.

After deciding that both conditions should block the build, enable the gates explicitly:

```sh
matrixjunit linux=.matrixjunit-demo/linux.xml windows=.matrixjunit-demo/windows.xml \
  --fail-on missing --fail-on inconsistent
```

This run exits `1` because at least one selected gate triggered. `--fail-on failed` can also be added when any test failure or error should block the build. Repeat `--fail-on` to combine gates; unchanged rows can be included with `--all`.

Exit codes are `0` when no selected gate triggers, `1` when a selected gate triggers, and `2` for invalid input (for example, an unreadable or malformed report, duplicate identity, or fewer than two nonempty environments).

**An entirely omitted environment is different from a missing test.** MatrixJUnit compares only the `ENV=REPORT.xml` inputs you pass. If the Windows job is absent from the command, MatrixJUnit cannot infer that Windows was expected. In CI, enumerate the expected environment names, download each job's artifact, and fail the aggregation step if an expected artifact is unavailable. Avoid globbing only the reports that happened to succeed. Keep the original test-job status in branch protection.

## Safety and compatibility

Test identity uses classname and name, with the immediate suite name as fallback if classname is absent. Duplicate identities are errors. UTF-8 XML only. DTDs and entity declarations rejected; report and matrix limits apply. Raw failure details are never printed, but identifiers can contain sensitive data. Use trusted reports, keep reports private if necessary. See the repository README for detailed limits.

## GitHub Pages

This Markdown site is ready for GitHub Pages branch deployment. In the repository settings select Pages, Deploy from a branch, main, /docs. Deployment has not been enabled or verified.
