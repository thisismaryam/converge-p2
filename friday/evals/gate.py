"""FRIDAY's eval gate (friday-w10 m5). GitHub Actions runs it after the eval:

    python -m friday.evals.gate results.json --main main-results.json

It exits 1 (a red cross, merge blocked) when fewer than `line` questions pass, or when a code check fails on a
question it passed on main. GitHub reads only the exit code, never what it prints (deck s3-w10-d5).
"""
import argparse
import json
import os
import sys


def new_failures(results, main):
    """Sorted [(id, check)] for every code check that passed on main and fails now (lab-s3v2-eval-gate)."""
    before = {r["id"]: r["checks"] for r in main}
    out = []
    for r in results:
        old = before.get(r["id"], {})
        for name, ok in r["checks"].items():
            if not ok and old.get(name) is True:
                out.append((r["id"], name))
    return sorted(out)


def decide(results, main, line):
    """{"passed", "cases", "line", "new_failures", "gate": "pass" or "fail"}."""
    passed = sum(1 for r in results if r["passed"])
    broken = new_failures(results, main)
    # TODO 6 (deck s3-w10-d5, and lab-s3v2-eval-gate decide): the gate is "pass" only when passed is at least line
    #   AND there are no new failures. Anything else is "fail".
    gate = "pass"
    return {"passed": passed, "cases": len(results), "line": line, "new_failures": broken, "gate": gate}


def main(argv=None):
    parser = argparse.ArgumentParser(description="FRIDAY's eval gate")
    parser.add_argument("results")
    parser.add_argument("--main", default="main-results.json")
    args = parser.parse_args(argv)
    with open(args.results, encoding="utf-8") as f:
        run = json.load(f)
    main_rows = []
    if os.path.exists(args.main):
        with open(args.main, encoding="utf-8") as f:
            main_rows = json.load(f)["results"]
    decision = decide(run["results"], main_rows, run["line"])
    print(f"{decision['passed']}/{decision['cases']} passed, line {decision['line']}: gate {decision['gate']}")
    for qid, check in decision["new_failures"]:
        print(f"  new failure: {check} on {qid} (it passed on main)")
    return 0 if decision["gate"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
