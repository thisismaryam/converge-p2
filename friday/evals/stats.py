"""The numbers on FRIDAY's report card (friday-w10 m3 and m4)."""
import math


def ci95(passed, n):
    """The 95% interval for a pass rate of passed out of n, as [low, high], clipped to 0 and 1."""
    p = passed / n
    half = 1.96 * math.sqrt(p * (1 - p) / n)
    return [round(max(0.0, p - half), 4), round(min(1.0, p + half), 4)]


def rates(caught, missed, false_alarm, all_good):
    """A judge's true positive and true negative rates from its four boxes, as (tpr, tnr)."""
    tpr = caught / (caught + missed) if caught + missed else 0.0
    tnr = all_good / (all_good + false_alarm) if all_good + false_alarm else 0.0
    return (round(tpr, 4), round(tnr, 4))
