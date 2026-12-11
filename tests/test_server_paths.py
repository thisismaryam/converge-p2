"""On Vercel only /tmp can be written: FRIDAY_DB and TRACE_FILE move the database and the trail there."""
import importlib
import json
import sys

from fastapi.testclient import TestClient

from friday.evals import score


def test_database_and_trace_file_come_from_the_environment(tmp_path, monkeypatch):
    db, traces = tmp_path / "friday.db", tmp_path / "traces.jsonl"
    monkeypatch.setenv("FRIDAY_DB", str(db))
    monkeypatch.setenv("TRACE_FILE", str(traces))
    monkeypatch.setattr(score, "call_model", lambda messages: "Hi there!")
    main = importlib.reload(sys.modules["server.main"]) if "server.main" in sys.modules else importlib.import_module("server.main")
    assert main.PATH == str(db) and main.TRACE_FILE == str(traces)
    r = TestClient(main.app).post("/chat", json={"message": "hello"})
    assert r.status_code == 200 and r.json()["reply"] == "Hi there!"
    assert db.exists(), "the database is created at FRIDAY_DB"
    assert json.loads(traces.read_text(encoding="utf-8").splitlines()[-1])["answer"] == "Hi there!"
