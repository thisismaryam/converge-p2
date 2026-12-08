"""The report card's own checks (friday-w10). Run from the folder that holds friday/:

    python -m pip install -r requirements.txt
    python -m pytest

No test calls a real model: the judge gets a pretend model, so GitHub can run these with the network off.
Each message names the TODO to look at.
"""
import json
import math

import pytest
from fastapi.testclient import TestClient

from friday.evals import api, checks, gate, judge, run, stats


def test_dates_check_on_the_hidden_shape():
    notes = "The picnic is on 2029-04-17."
    assert checks.dates_ok("The picnic is on 2029-04-17.", notes), "TODO 1 in checks.py: a date from the notes passes"
    assert not checks.dates_ok("The picnic is on 2029-04-18.", notes), "TODO 1 in checks.py: 2029-04-18 is not in the notes, so it fails"


def test_ci95_is_the_normal_formula():
    low, high = stats.ci95(40, 50)
    half = 1.96 * math.sqrt(0.8 * 0.2 / 50)
    assert low == pytest.approx(0.8 - half, abs=1e-3) and high == pytest.approx(0.8 + half, abs=1e-3), f"TODO 2 in stats.py: 40 of 50 is 0.8 plus or minus {half:.3f}, got {[low, high]}"
    assert stats.ci95(50, 50) == [1.0, 1.0], "TODO 2: a perfect score has no wobble left in the formula, so [1.0, 1.0]"


def test_rates_from_the_four_boxes():
    assert stats.rates(17, 3, 4, 36) == (pytest.approx(0.85), pytest.approx(0.9)), "TODO 3 in stats.py: 17 caught of 20 wrong is TPR 0.85; 36 of 40 fine passed is TNR 0.9"


def test_the_judge_reads_only_pass_or_fail():
    ok = judge.read_verdict('{"reason": "2029-04-18 is not in the notes.", "verdict": "FAIL"}')
    assert ok == {"reason": "2029-04-18 is not in the notes.", "verdict": "FAIL"}, f"TODO 5 in judge.py: read the verdict from the reply, got {ok!r}"
    with pytest.raises(ValueError):
        judge.read_verdict('{"reason": "meh", "verdict": "MOSTLY"}')


def test_the_gate_blocks_under_the_line_and_on_a_new_failure():
    main = [{"id": "q1", "checks": {"dates": True}, "passed": True}, {"id": "q2", "checks": {"dates": True}, "passed": True}]
    worse = [{"id": "q1", "checks": {"dates": False}, "passed": False}, {"id": "q2", "checks": {"dates": True}, "passed": True}]
    assert gate.decide(main, main, 2)["gate"] == "pass"
    assert gate.decide(worse, main, 1)["gate"] == "fail", "TODO 6 in gate.py: dates newly fails on q1, so the gate fails even above the line"
    assert gate.decide(main, main, 3)["gate"] == "fail", "TODO 6 in gate.py: 2 passed is under a line of 3, so the gate fails"


def test_your_line_and_your_own_judge_are_set():
    assert run.LINE > 0, "TODO 7 in run.py: set LINE to the line from your PLAN.md (the fewest questions that must pass)"
    assert len(judge.JUDGES) >= 2, "TODO 4 in judge.py: add your own judge, for the failure code can't catch, next to dates"
    for name, j in judge.JUDGES.items():
        assert j.get("looks_for") and "PASS" in j.get("prompt", "") and "FAIL" in j.get("prompt", ""), f"TODO 4: judge {name} needs looks_for and a prompt with its PASS and FAIL rule"


def test_a_fake_run_writes_a_report_the_gate_reads(tmp_path):
    out = tmp_path / "results.json"
    run.main(["--out", str(out), "--fake"])
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["cases"] == len(run.load_cases()) and len(report["results"]) == report["cases"]
    assert report["pass_rate"] == pytest.approx(report["passed"] / report["cases"], abs=0.005)
    low, high = report["ci95"]
    assert low <= report["pass_rate"] <= high
    assert gate.main([str(out), "--main", str(out)]) in (0, 1)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("CONVERGE_VERIFIER_TOKEN", "test-key")
    monkeypatch.setattr(judge, "ask_model", lambda prompt: '{"reason": "fake", "verdict": "FAIL"}')
    monkeypatch.setitem(judge.JUDGES, "dates", dict(judge.JUDGES["dates"]))
    return TestClient(_app())


def _app():
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(api.router)
    return app


def test_check_endpoint_has_a_dates_check(client):
    r = client.post("/evals/check", json={"question": "When?", "notes": "On 2029-04-17.", "answer": "On 2029-04-18."})
    assert r.status_code == 200 and r.json()["checks"]["dates"] is False, f"TODO 1: /evals/check should fail the dates check here, got {r.json()}"


def test_judge_endpoint_needs_the_key(client):
    body = {"judge": "dates", "question": "When?", "notes": "On 2029-04-17.", "answer": "On 2029-04-17."}
    assert client.post("/evals/judge", json=body).status_code == 401
    assert client.post("/evals/judge", json=body, headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert client.post("/evals/judge", json={**body, "judge": "nobody"}, headers={"Authorization": "Bearer test-key"}).status_code == 404
    monkey = client.post("/evals/judge", json=body, headers={"Authorization": "Bearer test-key"})
    assert monkey.status_code == 200 and monkey.json()["verdict"] in ("PASS", "FAIL")


def test_the_real_run_gives_friday_its_instructions_and_the_notes(monkeypatch):
    sent = []
    monkeypatch.setattr(judge, "call_model", lambda messages: sent.append(messages) or "Movie night is on 2029-04-20.")
    answer = run.ask_friday("When is movie night?", "Movie night is on 2029-04-20 at 19:00.")
    assert answer == "Movie night is on 2029-04-20.", "ask_friday returns the model's reply as it is"
    system, user = sent[0]
    assert system["role"] == "system" and system["content"].startswith(run.friday_system()), "TODO 8 in run.py: the first message is FRIDAY's own instructions"
    assert user["role"] == "user" and "2029-04-20 at 19:00" in user["content"] and "When is movie night?" in user["content"], "TODO 8 in run.py: the case's notes and question go to the model"


def test_the_model_call_reads_the_season_2_settings_and_waits_out_a_429(monkeypatch):
    import io
    import urllib.error
    monkeypatch.delenv("MODEL_BASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="MODEL_BASE_URL"):
        judge.call_model([{"role": "user", "content": "hi"}])
    monkeypatch.setenv("MODEL_BASE_URL", "https://models.example/v1/")
    monkeypatch.setenv("FRIDAY_MODEL", "some-model")
    monkeypatch.setenv("MODEL_API_KEY", "not-a-real-key")
    calls = []

    def fake_urlopen(req, timeout):
        calls.append(req)
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", {"Retry-After": "1"}, None)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": "PASS"}}]}).encode())
    monkeypatch.setattr(judge.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(judge.time, "sleep", lambda s: None)
    assert judge.call_model([{"role": "user", "content": "hi"}]) == "PASS"
    assert [c.full_url for c in calls] == ["https://models.example/v1/chat/completions"] * 2, "one 429, then a retry, to the base URL plus /chat/completions"
    assert calls[0].get_header("Authorization") == "Bearer not-a-real-key"
