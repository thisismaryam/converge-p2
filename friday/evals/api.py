"""The report card's endpoints (friday-w10 contract). Add them to your FRIDAY server from Project 1:

    from friday.evals.api import router as evals_router
    app.include_router(evals_router)

GET /evals/latest serves main-results.json: after each merge, run the eval on main and commit the file
(python -m friday.evals.run --out main-results.json), so the live app shows a run of a commit on main.
GET /evals/judges serves judges.json, the numbers from measuring your judges on the test split you kept apart.
"""
import hmac
import json
import os

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel

from friday.evals import checks, judge, stats

router = APIRouter()
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


class Case(BaseModel):
    question: str
    notes: str
    answer: str


class JudgeCase(Case):
    judge: str


def require_verifier(authorization: str = Header("")):
    """Only the Converge checker may spend your model quota: its key arrives as "Bearer <key>".
    The key is CONVERGE_VERIFIER_TOKEN, set on your host (the project page shows it). compare_digest compares
    in constant time, like the password check in Season 2 week 8."""
    expected = os.environ.get("CONVERGE_VERIFIER_TOKEN", "")
    if not expected or not hmac.compare_digest(authorization, "Bearer " + expected):
        raise HTTPException(status_code=401, detail="a valid key is needed")


@router.post("/evals/check")
def check(case: Case):
    found = checks.run_checks(case.question, case.notes, case.answer)
    return {"pass": all(found.values()), "checks": found}


@router.post("/evals/judge", dependencies=[Depends(require_verifier)])
def run_judge(case: JudgeCase):
    if case.judge not in judge.JUDGES:
        raise HTTPException(status_code=404, detail="no judge with that name")
    return judge.judge(case.judge, case.question, case.notes, case.answer)


@router.get("/evals/latest")
def latest():
    path = os.path.join(ROOT, "main-results.json")
    if not os.path.exists(path):
        raise HTTPException(status_code=404, detail="no run yet: run the eval on main and commit main-results.json")
    with open(path, encoding="utf-8") as f:
        report = json.load(f)
    return {k: v for k, v in report.items() if k != "results"}


@router.get("/evals/judges")
def judges():
    with open(os.path.join(HERE, "judges.json"), encoding="utf-8") as f:
        saved = json.load(f)
    out = []
    for name, j in saved.items():
        t = j["test"]
        tpr, tnr = stats.rates(t["caught"], t["missed"], t["false_alarm"], t["all_good"])
        n = t["caught"] + t["missed"] + t["false_alarm"] + t["all_good"]
        out.append({"name": name, "looks_for": judge.JUDGES[name]["looks_for"] if name in judge.JUDGES else j.get("looks_for", ""),
                    "dev": {"n": j["dev"]["n"]}, "test": {**t, "n": n, "tpr": tpr, "tnr": tnr}})
    return {"judges": out}
