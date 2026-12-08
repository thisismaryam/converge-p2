"""FRIDAY's code checks, behind POST /evals/check (friday-w10 m3). No model call, ever: free, instant, exact.

Copy your week 9 checks here. The checker sends 12 hidden cases to the check named "dates", each with every date
written as YYYY-MM-DD, and zero or one planted wrong date.
"""
import re

DATE = r"\d{4}-\d{2}-\d{2}"   # deck s3-w9-d4, note "Every date, in code"
MAX_WORDS = 120


def not_empty(answer):
    return answer.strip() != ""


def dates_ok(answer, notes):
    """Passes when every date in the answer also appears in the notes."""
    return set(re.findall(DATE, answer)) <= set(re.findall(DATE, notes))


def short_enough(answer, max_words=MAX_WORDS):
    return len(answer.split()) <= max_words


def run_checks(question, notes, answer):
    """Every code check by name. The answer passes only when all of them pass."""
    return {"dates": dates_ok(answer, notes), "not_empty": not_empty(answer), "short": short_enough(answer)}
