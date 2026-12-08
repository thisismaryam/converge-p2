"""FRIDAY's score: runs FRIDAY on every question in questions.jsonl, applies the code checks, prints the score.

    python friday/evals/score.py           runs your real FRIDAY (ask_friday below: needs the model settings)
    python friday/evals/score.py --fake    runs a fake FRIDAY, with no network: this is what our checker runs

It prints "score: passed/total", then one line per check. Our checker runs it on a longer copy of
questions.jsonl, with questions you never wrote, so two rules: count every line of the file you are given
(never type 50), and the fake must answer any question at all.
"""
import json
import os
import random
import sys
import time
import urllib.error
import urllib.request

# the folder that holds friday/, so "from friday..." works when this file is run as a script
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from friday.evals.checks import run_checks  # noqa: E402

QUESTIONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "questions.jsonl")


def load_cases(path=None):
    """Every case in a JSON Lines file: one JSON object per line. Blank lines are skipped."""
    if path is None:
        path = QUESTIONS
    cases = []
    # TODO 7 (deck s3-w9-d5, note "One case per line"): open path with encoding="utf-8", go through it
    #   line by line, skip lines that are only spaces, and add json.loads(line) for each other line to cases.
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                cases.append(json.loads(line))
    return cases


def notes_text(case):
    """The notes as one string, whether you saved them as text or as a list of lines."""
    notes = case.get("notes", "")
    return " ".join(str(n) for n in notes) if isinstance(notes, list) else str(notes)


def fake_friday(question, notes):
    """A pretend FRIDAY for --fake: it answers any question, from the notes alone, with no network."""
    first = notes.split(".")[0].strip()
    return ("From your notes: " + first + ".") if first else "Not in my notes."


# FRIDAY's own instructions: SYSTEM from your Season 2 server/tools.py, so the score is your FRIDAY's score. The
# starter on its own has no server/, so it uses this one.
FALLBACK_SYSTEM = "You are FRIDAY, a helpful assistant. Answer in one or two short sentences."
NOTES_RULE = "Answer from the notes in the message only: they are everything you know for this question."


def friday_system():
    try:
        from server.tools import SYSTEM
    except ModuleNotFoundError as e:
        if e.name not in ("server", "server.tools"):
            raise   # server/ is here, but something it imports is missing (friday_db.py?): fix that, don't hide it
        return FALLBACK_SYSTEM
    return SYSTEM


def call_model(messages):
    """One request to your model, done for you, with your Season 2 FRIDAY's three settings: MODEL_BASE_URL (without
    /chat/completions), MODEL_API_KEY and FRIDAY_MODEL. A 429 or a 5xx waits 1, 2, 4, 8 seconds and tries again
    (Season 2 week 6, deck s2-w6-d4): fifty questions in a row is a burst for a free tier."""
    base = os.environ.get("MODEL_BASE_URL", "").rstrip("/")
    if not base or not os.environ.get("FRIDAY_MODEL"):
        raise SystemExit("set MODEL_BASE_URL, MODEL_API_KEY and FRIDAY_MODEL first (as for your Season 2 FRIDAY), or run with --fake")
    body = json.dumps({"model": os.environ["FRIDAY_MODEL"], "temperature": 0, "messages": messages}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "barbie/1.0", "Authorization": "Bearer " + os.environ.get("MODEL_API_KEY", "")}
    for attempt in range(5):
        req = urllib.request.Request(base + "/chat/completions", data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if (e.code != 429 and e.code < 500) or attempt == 4:
                raise
            time.sleep(min(30, 2 ** attempt) + random.uniform(0, 1))


def ask_friday(question, notes):
    """Your real FRIDAY on one case: its own instructions and model, with the case's notes in the message.

    In the app, FRIDAY's tools fetch the facts from your database. A test case brings its facts with it, in
    "notes", so the score hands them to the model instead: no database, no sign-in, no tools. Week 10's starter
    runs FRIDAY the same way, in CI. If your /chat route does more than one model call, take the same steps here.
    """
    messages = [{"role": "system", "content": friday_system() + "\n\n" + NOTES_RULE},
                {"role": "user", "content": f"My notes:\n{notes}\n\nQuestion: {question}"}]
    return call_model(messages)


def main():
    fake = "--fake" in sys.argv   # deck s3-w9-d5, note "One case per line": sys.argv is the command, word by word
    friday = fake_friday if fake else ask_friday
    cases = load_cases()
    passed = 0
    per_check = {}
    for case in cases:
        notes = notes_text(case)
        answer = friday(case["question"], notes)
        results = run_checks(case["question"], notes, answer)
        for name, ok in results.items():
            per_check[name] = per_check.get(name, 0) + (1 if ok else 0)
        if all(results.values()):
            passed += 1
    print(f"score: {passed}/{len(cases)}")
    for name, n in per_check.items():
        print(f"  {name}: {n}/{len(cases)}")


if __name__ == "__main__":
    main()
