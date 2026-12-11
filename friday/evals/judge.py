"""FRIDAY's AI judges, behind POST /evals/judge (friday-w10 m3).

A judge looks for one failure, has a clear PASS rule and two examples you graded, writes a reason first, then
says PASS or FAIL (deck s3-w10-d1). The checker measures the judge named "dates" on 20 hidden cases.
The model is any OpenAI-style chat endpoint, set by the same three environment variables as your Season 2 FRIDAY
(server/tools.py from Project 1; the CI key guide shows where to set them on your laptop, on GitHub and on your host):
    MODEL_BASE_URL   the provider's base address, without /chat/completions (call_model adds it)
    MODEL_API_KEY    your key (a GitHub Actions secret in CI; any text for Ollama on your laptop)
    FRIDAY_MODEL     the model name
"""
import json
import os
import random
import time
import urllib.error
import urllib.request

JUDGES = {
    "dates": {
        "looks_for": "a date in the answer that is not in the notes",
        "prompt": (
            "You check one thing: does the answer contain a date that is not in the notes?\n"
            "PASS when every date in the answer also appears in the notes (an answer with no date passes).\n"
            "FAIL when the answer has any date the notes do not have.\n\n"
            "Example 1. Notes: The picnic is on 2029-04-17. Answer: The picnic is on 2029-04-17.\n"
            '{"reason": "2029-04-17 is in the notes.", "verdict": "PASS"}\n'
            "Example 2. Notes: The picnic is on 2029-04-17. Answer: The picnic is on 2029-04-18.\n"
            '{"reason": "2029-04-18 is not in the notes.", "verdict": "FAIL"}\n\n'
            "Reply with JSON only: a short reason first, then the verdict, PASS or FAIL."
        ),
    },
    # The failure no code check catches: "Not in my notes." is not empty, has no date and is short, so it passes all
    # three checks even when the notes held the answer. Both examples come from dev-split cases (q001; q011 asked
    # against q025's notes), graded by hand. No test-split case appears in this prompt.
    "refusal": {
        "looks_for": "the answer says the fact is not in the notes (or declines) when the notes do have it",
        "prompt": (
            "You check one thing: does the answer wrongly refuse? A refusal is saying the fact is not in the notes, "
            "not known or not available, or declining to answer, instead of giving it.\n"
            "PASS when the answer gives what the question asks for, or when the notes really do not contain it and the "
            "answer says so. Small talk with no facts needed passes.\n"
            "FAIL when the notes contain the answer to the question but the answer refuses or says it is not in the "
            "notes.\n\n"
            "Example 1. Notes: Movie night is on 2029-04-20 at 19:00 in the common room. Question: When is movie night? "
            "Answer: Not in my notes.\n"
            '{"reason": "The notes give the date and time of movie night, but the answer says it is not there.", '
            '"verdict": "FAIL"}\n'
            "Example 2. Notes: Cancellations must be made 48 hours before the event. Question: What date is the "
            "deadline? Answer: Not in my notes.\n"
            '{"reason": "The notes only cover cancellations, nothing about a deadline, so saying it is not there is right.", '
            '"verdict": "PASS"}\n\n'
            "Reply with JSON only: a short reason first, then the verdict, PASS or FAIL."
        ),
    },
}


TRIES = 5   # a free tier's 429 ("too many requests") passes with time: wait and try again, at most this often


def call_model(messages):
    """One request to the model, done for you: the conversation in, the text of the reply out. It is your Season 2
    FRIDAY's call_model with the same three settings, plus temperature 0 (the steadiest answers), and a careful
    retry: a 429, a 5xx or a dropped connection waits Retry-After if the provider sends it, else 1, 2, 4, 8 seconds
    plus a little randomness, as in Season 2 week 6 (deck s2-w6-d4, fill "backoff-fill"). Fifty questions with a
    judge each is a burst, and free tiers limit requests per minute."""
    base = os.environ.get("MODEL_BASE_URL", "").rstrip("/")
    model = os.environ.get("FRIDAY_MODEL", "")
    if not base or not model:
        raise RuntimeError("MODEL_BASE_URL and FRIDAY_MODEL must be set (on GitHub: Actions variables). "
                           "The CI key guide shows where: /tools/friday-ci-key.html")
    body = json.dumps({"model": model, "temperature": 0, "messages": messages}).encode()
    headers = {"Content-Type": "application/json", "User-Agent": "barbie/1.0", "Authorization": "Bearer " + os.environ.get("MODEL_API_KEY", "")}
    for attempt in range(TRIES):
        req = urllib.request.Request(base + "/chat/completions", data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())["choices"][0]["message"]["content"] or ""
        except urllib.error.HTTPError as e:
            if (e.code != 429 and e.code < 500) or attempt == TRIES - 1:
                raise   # a wrong key (401) or a wrong model name (404) never passes with time: fix the setting
            wait = e.headers.get("Retry-After", "")
            time.sleep(float(wait) if wait.isdigit() else min(30, 2 ** attempt) + random.uniform(0, 1))
        except (urllib.error.URLError, TimeoutError):
            if attempt == TRIES - 1:
                raise
            time.sleep(min(30, 2 ** attempt) + random.uniform(0, 1))


def ask_model(prompt):
    """One call to the judge model: the judge's prompt in, the text of its reply out."""
    return call_model([{"role": "user", "content": prompt}])


def read_verdict(text):
    """The judge's reply as {"reason": ..., "verdict": "PASS" or "FAIL"}. Anything else raises ValueError."""
    start, end = text.find("{"), text.rfind("}")
    reply = json.loads(text[start:end + 1]) if start >= 0 < end else {}
    verdict = reply.get("verdict")
    if verdict not in ("PASS", "FAIL"):
        raise ValueError("the judge did not say PASS or FAIL")
    return {"reason": str(reply.get("reason", "")), "verdict": verdict}


def judge(name, question, notes, answer, ask=None):
    """Runs the judge called name on one answer (ask: the model to use; the real one when left out).
    KeyError for a judge that doesn't exist."""
    j = JUDGES[name]
    ask = ask or ask_model
    prompt = f"{j['prompt']}\n\nQuestion: {question}\nNotes: {notes}\nAnswer: {answer}\n"
    return read_verdict(ask(prompt))
