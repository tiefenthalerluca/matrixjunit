# Roadmap

## Preview validation

- Obtain real-world, sanitized JUnit fixtures from pytest, Maven Surefire, Jest and Go.
- Test GitHub Actions on Linux, Windows and macOS with multiple Python versions.
- Verify name availability and publish the reviewed package on PyPI using trusted publishing.
- Collect feedback from projects that already use CI matrices.

## Candidate improvements (not commitments)

- Explicit expected-environment manifest and expected shard counts.
- Documented exclusions for intentionally platform-specific tests, with tests for false negatives.
- GitHub job-summary Markdown renderer with safe escaping.
- Benchmark large matrices; reduce peak memory.
- Publish 1.0 only after compatibility and API stability are validated.

## Suggested first issues

- Add a synthetic Maven Surefire nested-suite fixture and expected outcomes.
- Add a UTF-8 BOM compatibility test and document report encodings.
- Document intentionally platform-specific tests and safe gate configuration.
- Benchmark a 10,000-test matrix and report memory and time, without artificial usage metrics.
