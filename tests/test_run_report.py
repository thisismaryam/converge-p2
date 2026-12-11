"""The run records how long FRIDAY took on each case, so the report's speed is measured, not guessed."""
from friday.evals import run


def test_every_row_has_its_answer_time_and_the_summary_has_the_average():
    cases = run.load_cases()
    report = run.run(cases, run.fake_friday, run.fake_judge, line=1)
    assert report["cases"] == len(cases) == 50
    assert all(isinstance(r["ms"], int) and r["ms"] >= 0 for r in report["results"])
    assert report["avg_answer_ms"] == round(sum(r["ms"] for r in report["results"]) / len(cases))
    assert set(report["results"][0]) == {"id", "checks", "judges", "passed", "ms"}
