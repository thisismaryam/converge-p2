"""Measure the judges against my own grades (friday-w10 m3). Two steps, with my grading in between:

    python -m friday.evals.measure_judges --collect   asks my real FRIDAY all 50 questions, writes to_grade.jsonl
    (I open to_grade.jsonl and fill in every "human" grade by hand: PASS or FAIL, for each judge)
    python -m friday.evals.measure_judges --judge dates --split dev    as often as I like, while improving the prompt
    python -m friday.evals.measure_judges --judge dates --split test   once per judge, writes its numbers to judges.json

to_grade.jsonl holds one answer per line: its id, the split (dev or test), the question, notes and answer, where the
answer came from ("kind": "real" for FRIDAY's own answer, "edited" for one I changed on purpose to plant the
failure) and my grade for each judge ("human": {"dates": "PASS" or "FAIL", "refusal": "PASS" or "FAIL"}). The split
is by question: q001, q011 and q025 are dev, every other question is test, so no question is on both sides (an edited
answer such as q004-e1 goes with its question).

Dev cases are the ones I look at while writing each judge's prompt and picking its examples: run a judge on dev, read
the disagreements, improve the prompt, run dev again. When the prompt is final, run that judge on test exactly once:
it never saw those answers, so the four boxes say how it does on answers it was not tuned on. A second test run of the
same judge is refused, because tuning on test results would make them meaningless.
"""
import argparse
import json
import os
import re
import sys

from friday.evals import judge, run, stats

HERE = os.path.dirname(os.path.abspath(__file__))
CASES = os.path.join(HERE, "to_grade.jsonl")
OUT = os.path.join(HERE, "judges.json")


DEV = {"q001", "q011", "q025"}   # the questions the judges' prompts and examples come from


def split_of(case_id):
    """dev for q001, q011 and q025 (and answers edited from them), test for every other question."""
    return "dev" if re.match(r"q\d+", case_id).group() in DEV else "test"


def collect(cases, friday, path=CASES):
    """Asks FRIDAY every case and writes to_grade.jsonl with empty grades. Never overwrites grades already there."""
    if os.path.exists(path):
        raise SystemExit(f"{path} already exists: it may hold your grades. Move it away first to collect again.")
    rows = []
    for case in cases:
        notes = run.notes_text(case)
        rows.append({"id": case["id"], "split": split_of(case["id"]), "kind": "real", "question": case["question"],
                     "notes": notes, "answer": friday(case["question"], notes),
                     "human": {name: "" for name in judge.JUDGES}})
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return rows


def load(path=CASES):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def ungraded(cases, names, split):
    """[(id, judge)] for every grade on this split that is not PASS or FAIL yet."""
    return [(c["id"], name) for c in cases if c["split"] == split for name in names
            if c.get("human", {}).get(name) not in ("PASS", "FAIL")]


def already_tested(saved, name):
    """True when judges.json already holds a test measurement for this judge."""
    return sum(saved.get(name, {}).get("test", {}).values() or [0]) > 0


def boxes(rows):
    """The four boxes from (human, judge) pairs. A failure is what a judge looks for, so FAIL is the positive."""
    out = {"caught": 0, "missed": 0, "false_alarm": 0, "all_good": 0}
    for human, said in rows:
        if human == "FAIL":
            out["caught" if said == "FAIL" else "missed"] += 1
        else:
            out["false_alarm" if said == "FAIL" else "all_good"] += 1
    return out


def measure(cases, names, split, ask=None):
    """Runs each named judge on one split. Returns ({name: its four boxes}, every verdict with its reason)."""
    report, detail = {}, []
    for name in names:
        pairs = []
        for c in (c for c in cases if c["split"] == split):
            said = judge.judge(name, c["question"], c["notes"], c["answer"], ask=ask)
            human = c["human"][name]
            pairs.append((human, said["verdict"]))
            detail.append({"id": c["id"], "judge": name, "human": human, **said})
        report[name] = boxes(pairs)
    return report, detail


def main(argv=None):
    parser = argparse.ArgumentParser(description="Collect FRIDAY's answers to grade, or measure a judge on dev or test")
    parser.add_argument("--collect", action="store_true", help="ask the real FRIDAY every question, write to_grade.jsonl")
    parser.add_argument("--judge", choices=sorted(judge.JUDGES), help="the judge to measure (default: every judge)")
    parser.add_argument("--split", choices=["dev", "test"], default="dev", help="dev while tuning; test once, at the end")
    parser.add_argument("--cases", default=CASES)
    parser.add_argument("--out", default=OUT)
    parser.add_argument("--detail", default="", help="also write every verdict, with its reason, to this file")
    args = parser.parse_args(argv)

    if args.collect:
        rows = collect(run.load_cases(), run.ask_friday, args.cases)
        print(f"wrote {len(rows)} answers to {args.cases}: grade every one by hand before measuring")
        return 0

    names = [args.judge] if args.judge else list(judge.JUDGES)
    cases = load(args.cases)
    missing = ungraded(cases, names, args.split)
    if missing:
        print(f"{len(missing)} {args.split} grades are still empty, so no judge was run. First few:", file=sys.stderr)
        for cid, name in missing[:10]:
            print(f"  {cid}: {name}", file=sys.stderr)
        return 1
    saved = {}
    if args.split == "test" and os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as f:
            saved = json.load(f)
        done = [name for name in names if already_tested(saved, name)]
        if done:
            print(f"{', '.join(done)} already measured on test (see {args.out}): a judge runs on test once.", file=sys.stderr)
            return 1
    report, detail = measure(cases, names, args.split)
    if args.split == "test":   # only the test run is the judge's measurement; dev runs write nothing
        dev_n = sum(1 for c in cases if c["split"] == "dev")
        saved.update({name: {"dev": {"n": dev_n}, "test": counts} for name, counts in report.items()})
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(saved, f, indent=1)
            f.write("\n")
    if args.detail:
        with open(args.detail, "w", encoding="utf-8") as f:
            for row in detail:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    for name, counts in report.items():
        tpr, tnr = stats.rates(**counts)
        print(f"{name} on {args.split}: {counts}, TPR {tpr}, TNR {tnr}")
    disagree = [d for d in detail if d["human"] != d["verdict"]]
    print(f"\n{len(disagree)} disagreements (me vs the judge):")
    for d in disagree:
        print(f"  {d['id']} {d['judge']}: I said {d['human']}, the judge said {d['verdict']}: {d['reason']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
