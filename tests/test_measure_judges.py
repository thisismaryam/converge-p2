"""Collecting answers to grade and measuring the judges. No real model: FRIDAY and the judge are pretend."""
import json

import pytest

from friday.evals import judge, measure_judges, run


def test_split_is_q001_q011_q025_dev_and_every_other_question_test():
    cases = run.load_cases()
    dev = [c["id"] for c in cases if measure_judges.split_of(c["id"]) == "dev"]
    assert dev == ["q001", "q011", "q025"] and len(cases) - len(dev) == 47
    assert measure_judges.split_of("q011-e1") == "dev" and measure_judges.split_of("q004-e1") == "test"


def test_collect_writes_every_case_with_empty_grades_and_never_overwrites(tmp_path):
    path = tmp_path / "to_grade.jsonl"
    cases = [{"id": "q011", "question": "When?", "notes": "On 2029-04-17."},
             {"id": "q002", "question": "Who?", "notes": ["Ask the desk.", "Open 9-5."]}]
    measure_judges.collect(cases, lambda q, n: "answer to " + q, str(path))
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [r["id"] for r in rows] == ["q011", "q002"]
    assert [r["split"] for r in rows] == ["dev", "test"]
    assert rows[1]["notes"] == "Ask the desk. Open 9-5." and rows[0]["answer"] == "answer to When?"
    assert rows[0]["human"] == {name: "" for name in judge.JUDGES}, "grades start empty: only a human fills them in"
    with pytest.raises(SystemExit):
        measure_judges.collect(cases, lambda q, n: "x", str(path))


def test_boxes_treat_fail_as_the_positive():
    pairs = [("FAIL", "FAIL"), ("FAIL", "PASS"), ("PASS", "FAIL"), ("PASS", "PASS"), ("PASS", "PASS")]
    assert measure_judges.boxes(pairs) == {"caught": 1, "missed": 1, "false_alarm": 1, "all_good": 2}


def _case(cid, dates, refusal, answer="On 2029-04-17."):
    return {"id": cid, "split": measure_judges.split_of(cid), "kind": "real", "question": "When?",
            "notes": "On 2029-04-17.", "answer": answer, "human": {"dates": dates, "refusal": refusal}}


CASES = [_case("q001", "FAIL", "PASS"), _case("q002", "FAIL", "PASS"), _case("q004", "PASS", "PASS")]
FAIL = '{"reason": "r", "verdict": "FAIL"}'


def test_measure_runs_one_judge_on_one_split():
    seen = []
    report, detail = measure_judges.measure(CASES, ["dates"], "test", ask=lambda p: seen.append(p) or FAIL)
    assert len(seen) == 2, "only q002 and q004 (test) are judged, by dates only"
    assert report == {"dates": {"caught": 1, "missed": 0, "false_alarm": 1, "all_good": 0}}
    assert all(d["id"] in ("q002", "q004") and d["reason"] == "r" for d in detail)
    report, detail = measure_judges.measure(CASES, ["refusal"], "dev", ask=lambda p: FAIL)
    assert report == {"refusal": {"caught": 0, "missed": 0, "false_alarm": 1, "all_good": 0}}, "q001 only, by refusal"
    assert [d["id"] for d in detail] == ["q001"]


def _write(path, cases):
    path.write_text("".join(json.dumps(c) + "\n" for c in cases), encoding="utf-8")


def test_main_runs_no_judge_until_that_splits_grades_are_in(tmp_path, monkeypatch):
    cases, out = tmp_path / "to_grade.jsonl", tmp_path / "judges.json"
    _write(cases, [_case("q001", "PASS", "PASS"), _case("q002", "PASS", "")])
    monkeypatch.setattr(judge, "ask_model", lambda p: pytest.fail("no judge may run before grading is done"))
    assert measure_judges.main(["--split", "test", "--cases", str(cases), "--out", str(out)]) == 1
    assert not out.exists()


def test_dev_runs_print_disagreements_and_write_nothing(tmp_path, monkeypatch, capsys):
    cases, out = tmp_path / "to_grade.jsonl", tmp_path / "judges.json"
    _write(cases, [_case("q001", "PASS", "PASS"), _case("q002", "", "")])   # test grades may still be empty
    monkeypatch.setattr(judge, "ask_model", lambda p: '{"reason": "made-up reason", "verdict": "FAIL"}')
    for _ in range(2):   # dev may be run again and again while the prompt improves
        assert measure_judges.main(["--judge", "dates", "--split", "dev", "--cases", str(cases), "--out", str(out)]) == 0
    assert not out.exists(), "a dev run is not the judge's measurement"
    assert "q001 dates: I said PASS, the judge said FAIL: made-up reason" in capsys.readouterr().out


def test_each_judge_runs_on_test_exactly_once(tmp_path, monkeypatch):
    cases, out = tmp_path / "to_grade.jsonl", tmp_path / "judges.json"
    _write(cases, [_case("q001", "PASS", "PASS"), _case("q002", "FAIL", "PASS"), _case("q004", "PASS", "PASS")])
    out.write_text(json.dumps({"dates": {"dev": {"n": 0}, "test": {"caught": 0, "missed": 0, "false_alarm": 0, "all_good": 0}}}))
    monkeypatch.setattr(judge, "ask_model", lambda p: '{"reason": "r", "verdict": "FAIL"}')
    args = ["--split", "test", "--cases", str(cases), "--out", str(out)]
    assert measure_judges.main(["--judge", "dates"] + args) == 0
    assert measure_judges.main(["--judge", "refusal"] + args) == 0
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["dates"] == {"dev": {"n": 1}, "test": {"caught": 1, "missed": 0, "false_alarm": 1, "all_good": 0}}
    assert saved["refusal"] == {"dev": {"n": 1}, "test": {"caught": 0, "missed": 0, "false_alarm": 2, "all_good": 0}}
    assert measure_judges.main(["--judge", "dates"] + args) == 1, "a second test run of the same judge is refused"
    assert json.loads(out.read_text(encoding="utf-8")) == saved
