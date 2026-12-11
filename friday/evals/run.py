"""FRIDAY's report card run (friday-w10 m4):

    python -m friday.evals.run --out results.json           your real FRIDAY and judges (needs the model settings)
    python -m friday.evals.run --out results.json --fake    a pretend FRIDAY and judge, no network

`python -m friday.evals.run` runs this file as part of the friday package, so it can import friday.evals.checks.
That needs friday/__init__.py and friday/evals/__init__.py (both are here). argparse reads --out and --fake.

It writes one JSON file: the summary GET /evals/latest serves, plus one entry per question
(id, checks, judges, passed, ms), which the gate compares with main's.

The real run asks your real FRIDAY: its own instructions and its own model, with each case's notes in front of it
(ask_friday below, deck s3-w10-d5, note "How the test runs FRIDAY"). It needs no database, no sign-in and no tools,
only the three model settings from Season 2, which is why GitHub's computers can run it.
"""
import argparse
import json
import os
import subprocess
import time
import uuid
from datetime import datetime, timezone

from friday.evals import checks, judge, stats

LINE = 42   # 2 below the 44/50 baseline (run 306379be0879): a run of 50 wobbles by a case or two. See EVAL-REPORT.md.
QUESTIONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.jsonl")


def load_cases(path=QUESTIONS):
    """Your week 9 questions: one JSON object per line (deck s3-w9-d5)."""
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def notes_text(case):
    notes = case.get("notes", "")
    return " ".join(str(n) for n in notes) if isinstance(notes, list) else str(notes)


def fake_friday(question, notes):
    first = notes.split(".")[0].strip()
    return ("From your notes: " + first + ".") if first else "Not in my notes."


def fake_judge(prompt):
    return '{"reason": "fake judge for --fake runs", "verdict": "PASS"}'


# FRIDAY's own instructions. Your Season 2 FRIDAY keeps them in server/tools.py as SYSTEM, and the eval uses that
# same text, so a change to FRIDAY's prompt (like m5's worse-on-purpose pull request) changes its score: a prompt
# is code (deck s3-w10-d5, reel "A prompt is code"). The starter on its own has no server/, so it uses this one.
FALLBACK_SYSTEM = "You are FRIDAY, a helpful assistant. Answer in one or two short sentences."
NOTES_RULE = "Answer from the notes in the message only: they are everything you know for this question."


def friday_system():
    """SYSTEM from your FRIDAY's server/tools.py, or FALLBACK_SYSTEM when this repo has no server/ yet."""
    try:
        from server.tools import SYSTEM
    except ModuleNotFoundError as e:
        if e.name not in ("server", "server.tools"):
            raise   # server/ is here, but something it imports is missing (friday_db.py?): fix that, don't hide it
        return FALLBACK_SYSTEM
    return SYSTEM


def ask_friday(question, notes):
    """Your real FRIDAY on one test case: FRIDAY's own instructions and model, with the case's notes in front of it.

    In the app, FRIDAY's tools fetch the facts (your tasks, the weather) from the database and the internet, for a
    signed-in person. A test case brings its facts with it, in "notes", so the eval hands them to the model in the
    message instead: no database, no sign-in, no tools. The model is the one your app uses, through the same three
    settings (judge.call_model: MODEL_BASE_URL, MODEL_API_KEY, FRIDAY_MODEL).
    """
    # TODO 8 (deck s3-w10-d5, note "How the test runs FRIDAY"): this works as it is. If your /chat route does more
    #   than one model call (for example, it rewrites the question first), make ask_friday take the same steps, still
    #   with the case's notes in place of the database and tools, so the test grades what your users really get.
    messages = [{"role": "system", "content": friday_system() + "\n\n" + NOTES_RULE},
                {"role": "user", "content": f"My notes:\n{notes}\n\nQuestion: {question}"}]
    return judge.call_model(messages)


def this_commit():
    """The 40-character commit this run tested: GitHub's own on Actions, or git's at home."""
    sha = os.environ.get("GITHUB_SHA")
    if sha:
        return sha
    return subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def run(cases, friday, ask, line=LINE):
    rows = []
    by_check = {}
    for i, case in enumerate(cases, 1):
        print(f"Question {i}/{len(cases)} ({case['id']})", flush=True)   # progress: a real run takes minutes
        notes = notes_text(case)
        start = time.perf_counter()
        answer = friday(case["question"], notes)
        ms = round((time.perf_counter() - start) * 1000)   # how long FRIDAY took to answer, for the report's speed
        found = checks.run_checks(case["question"], notes, answer)
        verdicts = {name: judge.judge(name, case["question"], notes, answer, ask=ask)["verdict"] for name in judge.JUDGES}
        passed = all(found.values()) and all(v == "PASS" for v in verdicts.values())
        rows.append({"id": case["id"], "checks": found, "judges": verdicts, "passed": passed, "ms": ms})
        for name, ok in found.items():
            box = by_check.setdefault(name, {"passed": 0, "failed": 0})
            box["passed" if ok else "failed"] += 1
    n = len(rows)
    passed = sum(1 for r in rows if r["passed"])
    return {
        "run_id": uuid.uuid4().hex[:12],
        "commit": this_commit(),
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "cases": n,
        "passed": passed,
        "pass_rate": round(passed / n, 4) if n else 0.0,
        "ci95": stats.ci95(passed, n) if n else [0.0, 0.0],
        "line": line,
        "gate": "pass" if passed >= line else "fail",
        "by_check": by_check,
        "avg_answer_ms": round(sum(r["ms"] for r in rows) / n) if n else 0,
        "results": rows,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run FRIDAY's test and write the results")
    parser.add_argument("--out", default="results.json")
    parser.add_argument("--fake", action="store_true", help="a pretend FRIDAY and judge, with no network")
    args = parser.parse_args(argv)
    report = run(load_cases(), fake_friday if args.fake else ask_friday, fake_judge if args.fake else judge.ask_model)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=1)
    print(f"{report['passed']}/{report['cases']} passed, 95% interval {report['ci95']}, wrote {args.out}")


if __name__ == "__main__":
    main()
