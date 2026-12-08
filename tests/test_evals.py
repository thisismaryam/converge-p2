"""The test tests itself (friday-w9 m4). Run from the folder that holds friday/:

    python -m pytest

They fail until you fill in the TODOs, and each message names the TODO (or the milestone) to look at.
The last test checks your questions file, so it stays red until you have written your 50 questions.
Add your own tests too: one passing and one failing answer for every new check you write.
"""
import itertools
import json
import os
import re
import subprocess
import sys
import time

from friday.evals import checks, score, trace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIELDS = {"id", "question", "notes", "expected", "dims", "source"}


# ---- the code checks: each one on an answer that should pass and one that should fail

def test_dates_check_passes_known_dates_and_fails_a_new_one():
    notes = "The picnic is on 2029-04-17."
    assert checks.dates_ok("The picnic is on 2029-04-17.", notes), "TODO 5 in checks.py: a date that is in the notes should pass"
    assert not checks.dates_ok("The picnic is on 2029-04-18.", notes), "TODO 5 in checks.py: 2029-04-18 is not in the notes, so the answer should fail"
    assert checks.dates_ok("Sounds fun!", notes), "TODO 5 in checks.py: an answer with no date should pass"


def test_length_check_counts_words_not_letters():
    assert checks.short_enough("Movie night is Friday at 7, see you there!", max_words=40), "TODO 6 in checks.py: 9 words is under 40 (count words with split, not letters)"
    assert not checks.short_enough("word " * 41, max_words=40), "TODO 6 in checks.py: 41 words is over 40, so it should fail"


def test_empty_answer_fails():
    assert not checks.not_empty("   ")
    assert checks.not_empty("Friday.")


# ---- the trail

def test_redact_hides_emails_and_phones_but_keeps_dates():
    text = trace.redact("Call Sam on +44 7700 900123 or 555-123-4567, or write to sam.lee@example.com about 2029-04-17.")
    assert "sam.lee@example.com" not in text and "<email>" in text, f"TODO 3 in trace.py: the email should become <email>, got {text!r}"
    assert "7700 900123" not in text and "123-4567" not in text and "<phone>" in text, f"TODO 3 in trace.py: both phone numbers should become <phone>, got {text!r}"
    assert "2029-04-17" in text, f"TODO 3 in trace.py: the date 2029-04-17 must survive (it is not a phone number), got {text!r}"
    timed = trace.redact("Movie night is on 2029-04-20 19:00, and the dentist on 2029-04-17 10:30.")
    assert "2029-04-20 19:00" in timed and "2029-04-17 10:30" in timed, f"TODO 3 in trace.py: a date with a time must survive too (use the card's PHONE, with its two guards), got {timed!r}"


def test_a_span_records_when_it_started_and_how_long_it_took():
    t = trace.new_trace("When is movie night?")
    time.sleep(0.03)
    span = trace.start_span(t, "model call", "the prompt")
    time.sleep(0.05)
    trace.end_span(span, "Friday at 7")
    assert span["start_ms"] >= 20, f"TODO 1 in trace.py: the span began about 30 ms after the trace, but start_ms is {span['start_ms']}"
    assert 40 <= span["ms"] < 2000, f"TODO 1 and 2 in trace.py: the step took about 50 ms, but ms is {span['ms']}"


def test_save_trace_adds_one_line_per_trace(tmp_path):
    path = tmp_path / "traces.jsonl"
    for q in ("first question", "second question"):
        t = trace.new_trace(q)
        trace.end_trace(t, "an answer")
        trace.save_trace(t, str(path))
    assert path.exists(), "TODO 4 in trace.py: save_trace should create the file and add a line to it"
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2, f"TODO 4 in trace.py: two traces should be two lines (open with \"a\", never \"w\"), got {len(lines)}"
    assert json.loads(lines[1])["question"] == "second question"


# ---- the score script

def test_load_cases_reads_every_line(tmp_path):
    path = tmp_path / "q.jsonl"
    path.write_text('{"id": "a", "question": "one"}\n\n{"id": "b", "question": "two"}\n', encoding="utf-8")
    cases = score.load_cases(str(path))
    assert [c["id"] for c in cases] == ["a", "b"], f"TODO 7 in score.py: load_cases should give one dict per non-blank line, got {cases!r}"


def test_score_fake_prints_a_score_over_every_case():
    run = subprocess.run([sys.executable, "-B", os.path.join("friday", "evals", "score.py"), "--fake"], cwd=ROOT, capture_output=True, text=True, timeout=60)
    found = [m for m in (re.match(r"^score:\s*(\d+)\s*/\s*(\d+)", line) for line in run.stdout.splitlines()) if m]
    assert found, f"score.py --fake should print a line like score: 41/50. stdout: {run.stdout!r} stderr: {run.stderr[-300:]!r}"
    with open(os.path.join(ROOT, "friday", "evals", "questions.jsonl"), encoding="utf-8") as f:
        lines = len([line for line in f if line.strip()])
    total = int(found[-1].group(2))
    assert total == lines, f"TODO 7 in score.py: the total ({total}) should count every case in questions.jsonl ({lines})"


def test_the_real_score_gives_friday_its_instructions_and_the_notes(monkeypatch):
    sent = []
    monkeypatch.setattr(score, "call_model", lambda messages: sent.append(messages) or "On 2029-04-20.")
    assert score.ask_friday("When is movie night?", "Movie night is on 2029-04-20 at 19:00.") == "On 2029-04-20."
    system, user = sent[0]
    assert system["role"] == "system" and system["content"].startswith(score.friday_system()), "m3: the first message is FRIDAY's own instructions"
    assert "2029-04-20 at 19:00" in user["content"] and "When is movie night?" in user["content"], "m3: the case's notes and question go to the model"


# ---- the questions file itself (milestones m3 and m4)

def test_questions_file_covers_the_grid():
    cases = score.load_cases()
    assert cases, "TODO 7 in score.py: load_cases() found no cases in friday/evals/questions.jsonl"
    assert len(cases) >= 50, f"m3: questions.jsonl has {len(cases)} cases. Write at least 50, from real questions people asked FRIDAY."
    for c in cases:
        assert FIELDS <= set(c), f"m3: case {c.get('id')!r} is missing {sorted(FIELDS - set(c))}"
    ids = [c["id"] for c in cases]
    assert len(set(ids)) == len(ids), "m4: every id must be different"
    questions = [str(c["question"]).strip().lower() for c in cases]
    assert len(set(questions)) == len(questions), "m4: two questions are the same after trimming and lower-casing"
    assert sum(1 for c in cases if c["source"] == "real") >= 40, "m3: at least 40 cases need source \"real\" (a person really asked it)"
    names = sorted(cases[0]["dims"])
    assert 2 <= len(names) <= 3, f"m1: use two or three dimensions, found {names}"
    assert all(sorted(c["dims"]) == names for c in cases), f"m3: every case needs the same dimensions in dims: {names}"
    values = [sorted({json.dumps(c["dims"][n]) for c in cases}) for n in names]
    covered = {tuple(json.dumps(c["dims"][n]) for n in names) for c in cases}
    missing = [cell for cell in itertools.product(*values) if cell not in covered]
    assert not missing, f"m3: these cells of your grid have no question yet: {missing[:5]}"
    text = json.dumps(cases)
    assert not re.search(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", text), "m3: questions.jsonl holds an email address: replace it with <email> (trace.redact does it)"
    assert not re.search(r"(?:\+\d{1,3}[ -]?)?(?:\(?\d{3}\)?[ -])\d{3}[ -]\d{4}", text), "m3: questions.jsonl holds a phone number: replace it with <phone> (trace.redact does it)"


def test_questions_file_has_no_blank_lines_and_expected_passes_checks():
    with open(os.path.join(ROOT, "friday", "evals", "questions.jsonl"), encoding="utf-8") as f:
        raw_lines = f.read().splitlines()
    assert all(line.strip() for line in raw_lines), "questions.jsonl must not contain blank lines"
    for line in raw_lines:
        case = json.loads(line)
        assert isinstance(case, dict)
        notes = score.notes_text(case)
        results = checks.run_checks(case["question"], notes, case["expected"])
        assert all(results.values()), f"expected answer for {case['id']} failed checks: {results}"
