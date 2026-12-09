---
title: MatrixJUnit documentation
---

# MatrixJUnit

MatrixJUnit is a local CLI and Python library for checking JUnit test parity across CI environments.

## Installation and usage

Clone the repository and run `python -m pip install .`. Python 3.10+ is required. Then run `matrixjunit --help`.

Supply at least two unique environment labels as `ENV=PATH`. Repeat a label for disjoint shards. Labels are limited to letters, digits, underscores, dots and hyphens, 1–64 characters. Quote paths containing spaces. All input paths are read locally.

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

## Safety and compatibility

Test identity uses classname and name, with the immediate suite name as fallback if classname is absent. Duplicate identities are errors. UTF-8 XML only. DTDs and entity declarations rejected; report and matrix limits apply. Raw failure details are never printed, but identifiers can contain sensitive data. Use trusted reports, keep reports private if necessary. See the repository README for detailed limits.

Compatibility is verified against synthetic reports in the JUnit shapes produced by common runners, including a Maven Surefire-style testsuite with `classname`, `failure`, `error` and `skipped` elements. This is not a claim of complete Surefire support: only UTF-8 XML without DTDs or entities is accepted, and Surefire rerun/flaky elements such as `rerunFailure` or `flakyFailure` are not interpreted as failures. Properties and captured output are ignored.

## GitHub Pages

This Markdown site is ready for GitHub Pages branch deployment. In the repository settings select Pages, Deploy from a branch, main, /docs. Deployment has not been enabled or verified.
