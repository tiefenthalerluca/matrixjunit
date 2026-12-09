import json

import pytest

from matrixjunit import InputError, TestId as Identity, compare, read_report
from matrixjunit.cli import main


def report(tmp_path, name, xml):
    path = tmp_path / name
    path.write_text(xml, encoding="utf-8")
    return path


def test_read_nested_and_namespaced(tmp_path):
    p = report(tmp_path, "a.xml", '<testsuites xmlns="urn:test"><testsuite name="s">'
               '<testcase name="a"/><testcase name="b"><skipped/></testcase>'
               '<testsuite name="inner"><testcase classname="X" name="c"><error/>'
               '</testcase></testsuite></testsuite></testsuites>')
    assert read_report(p) == {Identity("s", "a"): "passed", Identity("s", "b"): "skipped",
                              Identity("X", "c"): "error"}


@pytest.mark.parametrize("xml", ["<bad/>", "<testsuite/>", "<testsuite>",
    '<testsuite><testcase/></testsuite>',
    '<testsuite><testcase name="a"/><testcase name="a"/></testsuite>',
    '<testsuite><testcase name="a"><failure/><skipped/></testcase></testsuite>',
    '<!DOCTYPE testsuite [<!ENTITY x "secret">]><testsuite><testcase name="&x;"/></testsuite>',
    '<testsuite><system-out><testcase name="fake"/></system-out></testsuite>'])
def test_invalid_reports(tmp_path, xml):
    with pytest.raises(InputError):
        read_report(report(tmp_path, "a.xml", xml))


def test_limits(tmp_path, monkeypatch):
    import matrixjunit.core as core
    monkeypatch.setattr(core, "MAX_BYTES", 10)
    with pytest.raises(InputError, match="size"):
        read_report(report(tmp_path, "a.xml", "<testsuite/>"))


def test_invalid_encoding(tmp_path):
    p = tmp_path / "bad.xml"
    p.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(InputError):
        read_report(p)


def test_compare_three_environments():
    a, b = Identity("C", "a"), Identity("C", "b")
    rows = compare({"linux": {a: "passed", b: "passed"},
                    "win": {a: "failure"}, "mac": {a: "passed", b: "skipped"}})
    assert rows[0].failed and rows[0].inconsistent and not rows[0].missing
    assert rows[1].missing and rows[1].inconsistent and not rows[1].failed


def test_missing_not_inconsistent():
    a, b = Identity("C", "a"), Identity("C", "b")
    rows = compare({"linux": {a: "passed", b: "passed"}, "win": {a: "passed"}})
    assert rows[1].missing and not rows[1].inconsistent


@pytest.mark.parametrize("reports", [{}, {"a": {}},
    {"a": {Identity("x", "y"): "unknown"}, "b": {Identity("x", "y"): "passed"}}])
def test_bad_matrix(reports):
    with pytest.raises(InputError):
        compare(reports)


def test_cli_json_and_gate(tmp_path, capsys):
    a = report(tmp_path, "a.xml", '<testsuite><testcase name="a"/><testcase name="b"/></testsuite>')
    b = report(tmp_path, "b.xml", '<testsuite><testcase name="a"><failure>SECRET</failure></testcase></testsuite>')
    assert main([f"linux={a}", f"win={b}", "--format", "json", "--fail-on", "missing"]) == 1
    output = capsys.readouterr().out
    assert "SECRET" not in output
    data = json.loads(output)
    assert data["environments"] == ["linux", "win"]
    assert data["counts"] == {"missing": 1, "inconsistent": 1, "failed": 1}


def test_cli_shards(tmp_path, capsys):
    a = report(tmp_path, "a.xml", '<testsuite><testcase name="a"/></testsuite>')
    b = report(tmp_path, "b.xml", '<testsuite><testcase name="b"/></testsuite>')
    c = report(tmp_path, "c.xml", '<testsuite><testcase name="a"/><testcase name="b"/></testsuite>')
    assert main([f"linux={a}", f"linux={b}", f"win={c}", "--fail-on", "missing"]) == 0
    assert "missing=0" in capsys.readouterr().out
    assert main([f"linux={a}", f"linux={a}", f"win={c}"]) == 2
    assert "duplicate" in capsys.readouterr().err


def test_cli_errors(tmp_path, capsys):
    assert main(["bad", "also-bad"]) == 2
    assert main([f"linux={tmp_path / 'missing.xml'}", "win=missing.xml"]) == 2
    assert str(tmp_path) not in capsys.readouterr().err


def test_terminal_escape(tmp_path, capsys):
    a = report(tmp_path, "a.xml", '<testsuite><testcase name="x&#10;y"/></testsuite>')
    assert main([f"linux={a}", f"win={a}", "--all"]) == 0
    assert 'x\\ny' in capsys.readouterr().out


# Synthetic Maven Surefire-style reports: one testsuite per class, with
# classname on each testcase and failure, error and skipped child elements.
# Metadata such as properties and system-out is intentionally included.
SUREFIRE_LINUX = '''<?xml version="1.0" encoding="UTF-8"?>
<testsuite xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" version="3.0"
           name="com.example.CalculatorTest" time="0.041" tests="4"
           errors="1" skipped="1" failures="1">
  <properties>
    <property name="java.version" value="17"/>
  </properties>
  <testcase name="testAdd" classname="com.example.CalculatorTest" time="0.01"/>
  <testcase name="testDivide" classname="com.example.CalculatorTest" time="0.01">
    <failure message="expected: &lt;2&gt; but was: &lt;1&gt;" type="org.opentest4j.AssertionFailedError">stack trace</failure>
  </testcase>
  <testcase name="testMultiply" classname="com.example.CalculatorTest" time="0.01">
    <skipped message="disabled on this platform"/>
  </testcase>
  <testcase name="testBroken" classname="com.example.CalculatorTest" time="0.01">
    <error message="boom" type="java.lang.IllegalStateException">stack trace</error>
  </testcase>
  <system-out>captured output</system-out>
</testsuite>
'''

# Second environment: testMultiply is intentionally absent, and testDivide
# was skipped instead of failing.
SUREFIRE_WINDOWS = '''<?xml version="1.0" encoding="UTF-8"?>
<testsuite version="3.0" name="com.example.CalculatorTest" tests="3">
  <testcase name="testAdd" classname="com.example.CalculatorTest"/>
  <testcase name="testDivide" classname="com.example.CalculatorTest">
    <skipped message="not supported on Windows"/>
  </testcase>
  <testcase name="testBroken" classname="com.example.CalculatorTest">
    <error message="boom"/>
  </testcase>
</testsuite>
'''


def test_maven_surefire_fixture(tmp_path):
    calc = "com.example.CalculatorTest"
    linux = read_report(report(tmp_path, "linux.xml", SUREFIRE_LINUX))
    windows = read_report(report(tmp_path, "windows.xml", SUREFIRE_WINDOWS))
    assert linux == {Identity(calc, "testAdd"): "passed",
                     Identity(calc, "testDivide"): "failure",
                     Identity(calc, "testMultiply"): "skipped",
                     Identity(calc, "testBroken"): "error"}
    assert windows == {Identity(calc, "testAdd"): "passed",
                       Identity(calc, "testDivide"): "skipped",
                       Identity(calc, "testBroken"): "error"}
    rows = {row.test.name: row for row in compare({"linux": linux, "windows": windows})}
    assert rows["testAdd"].outcomes == ("passed", "passed")
    assert not (rows["testAdd"].missing or rows["testAdd"].inconsistent
                or rows["testAdd"].failed)
    assert rows["testDivide"].outcomes == ("failure", "skipped")
    assert rows["testDivide"].inconsistent and rows["testDivide"].failed
    assert not rows["testDivide"].missing
    assert rows["testMultiply"].outcomes == ("skipped", "missing")
    assert rows["testMultiply"].missing and not rows["testMultiply"].inconsistent
    assert rows["testBroken"].outcomes == ("error", "error")
    assert rows["testBroken"].failed and not rows["testBroken"].inconsistent
