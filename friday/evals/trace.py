"""FRIDAY's trail: one trace per /chat call, with a span for every step (week 9, friday-w9 m3)."""
import json
import re
import time
import uuid

EMAIL = r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}"
PHONE = r"(?<![\d:])(?:\+\d{1,3}[ -]?\d{4}[ -]?\d{6}|(?:\+\d{1,3}[ -]?)?(?:\(?\d{3}\)?[ -])\d{3}[ -]\d{4})(?![\d:])"


def redact(text):
    """Returns text with every email address replaced by <email> and every phone number by <phone>."""
    text = str(text)
    text = re.sub(EMAIL, "<email>", text)
    text = re.sub(PHONE, "<phone>", text)
    return text


def new_trace(question):
    return {"id": uuid.uuid4().hex[:12], "question": redact(question), "t0": time.perf_counter(), "spans": []}


def start_span(trace, name, summary_in):
    span = {"name": name, "in": redact(
        summary_in)[:200], "start_ms": 0, "ms": 0, "out": "", "error": None}
    span["t0"] = time.perf_counter()
    span["start_ms"] = round((span["t0"] - trace["t0"]) * 1000)
    trace["spans"].append(span)
    return span


def end_span(span, summary_out, error=None):
    span["out"] = redact(summary_out)[:200]
    span["error"] = error
    span["ms"] = round((time.perf_counter() - span["t0"]) * 1000)
    return span


def end_trace(trace, answer, error=None):
    trace["answer"] = redact(answer)
    trace["ms"] = round((time.perf_counter() - trace["t0"]) * 1000)
    trace["error"] = error
    return trace


def save_trace(trace, path="traces.jsonl"):
    row = {k: v for k, v in trace.items() if k != "t0"}
    row["spans"] = [{k: v for k, v in s.items() if k != "t0"}
                    for s in trace["spans"]]
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")
    return row
