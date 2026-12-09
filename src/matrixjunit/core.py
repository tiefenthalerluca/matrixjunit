"""Bounded, local-only JUnit XML processing."""
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from xml.etree import ElementTree as ET

MAX_BYTES = 16 * 1024 * 1024
MAX_CASES = 100_000


class InputError(ValueError):
    """An input cannot be compared safely or unambiguously."""


@dataclass(frozen=True, order=True)
class TestId:
    classname: str
    name: str


@dataclass(frozen=True)
class Row:
    test: TestId
    outcomes: tuple[str, ...]

    @property
    def missing(self) -> bool:
        return "missing" in self.outcomes

    @property
    def inconsistent(self) -> bool:
        return len(set(self.outcomes) - {"missing"}) > 1

    @property
    def failed(self) -> bool:
        return bool({"failure", "error"}.intersection(self.outcomes))


def _tag(element: ET.Element) -> str:
    return element.tag.rsplit("}", 1)[-1]


def read_report(path: str | Path) -> dict[TestId, str]:
    """Read a UTF-8 JUnit report. Reject ambiguous identities and DTDs.

    Failure messages, captured output, properties and durations are ignored.
    Only test identifiers and outcomes enter the returned mapping.
    """
    try:
        with Path(path).open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
    except OSError:
        raise InputError("cannot read report") from None
    if len(raw) > MAX_BYTES:
        raise InputError("report exceeds size limit")
    try:
        source = raw.decode("utf-8-sig")
    except UnicodeError:
        raise InputError("report must be UTF-8") from None
    if "\x00" in source or "<!DOCTYPE" in source or "<!ENTITY" in source:
        raise InputError("DTD, entities and NUL bytes are not allowed")
    try:
        root = ET.fromstring(source)
    except (ET.ParseError, ValueError):
        raise InputError("invalid XML report") from None
    if _tag(root) not in {"testsuite", "testsuites"}:
        raise InputError("expected a testsuite or testsuites root")
    result: dict[TestId, str] = {}
    # Traverse suites only: testcase tags in extension payloads are not tests.
    pending = [root]
    while pending:
        suite = pending.pop()
        for case in suite:
            tag = _tag(case)
            if tag in {"testsuite", "testsuites"}:
                pending.append(case)
                continue
            if tag != "testcase":
                continue
            name = case.get("name", "")
            if not name.strip():
                raise InputError("testcase is missing a name")
            key = TestId(case.get("classname", suite.get("name", "")), name)
            if key in result:
                raise InputError("duplicate test identity in report")
            statuses = {_tag(child) for child in case} & {"error", "failure", "skipped"}
            if len(statuses) > 1:
                raise InputError("conflicting testcase outcomes")
            result[key] = next(iter(statuses), "passed")
            if len(result) > MAX_CASES:
                raise InputError("report exceeds test count limit")
    if not result:
        raise InputError("report contains no testcases")
    return result


def compare(reports: Mapping[str, Mapping[TestId, str]]) -> list[Row]:
    """Return sorted test rows in input environment order.

    Missing is distinct from skipped. At least two nonempty environments
    are required. No claim about flakiness is inferred from differences.
    """
    if len(reports) < 2 or any(not report for report in reports.values()):
        raise InputError("at least two nonempty environments are required")
    valid = {"passed", "failure", "error", "skipped"}
    for report in reports.values():
        if any(value not in valid for value in report.values()):
            raise InputError("unknown testcase outcome")
    keys = set().union(*(report.keys() for report in reports.values()))
    if len(keys) > MAX_CASES:
        raise InputError("matrix exceeds test count limit")
    return [Row(key, tuple(report.get(key, "missing") for report in reports.values()))
            for key in sorted(keys)]
