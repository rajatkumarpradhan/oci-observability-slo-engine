"""SLO error-budget and burn-rate engine (dependency-free).

Turns raw request counts into the numbers an SLO alert actually needs: how much
error budget is left, how fast it is being spent, and whether that spend
justifies a page, a ticket, or nothing yet. Implements the multi-window,
multi-burn-rate rule (a fast window and a slow window must both be over their
threshold before anyone is woken).

Offline arithmetic only; it does not call OCI Monitoring.

SLO document shape:

  {"name": "checkout-availability",
   "objective": 99.9,
   "window_days": 28,
   "indicator": "availability",
   "fast_burn": 14.4,
   "slow_burn": 6.0}
"""

import json
import sys

VALID_INDICATORS = ("availability", "latency")
VALID_WINDOWS = (1, 7, 28, 30)
MINUTES_PER_DAY = 24 * 60


def validate_slo(doc):
    """Return problems with an SLO definition document."""
    if not isinstance(doc, dict):
        return ["SLO document must be a JSON object"]
    problems = []
    name = doc.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append("SLO needs a name")
    objective = doc.get("objective")
    if isinstance(objective, bool) or not isinstance(objective, (int, float)):
        problems.append("objective must be a number")
    elif not 0 < objective < 100:
        problems.append("objective must be greater than 0 and less than 100")
    if doc.get("window_days") not in VALID_WINDOWS:
        problems.append("window_days must be one of %s" % (VALID_WINDOWS,))
    if doc.get("indicator") not in VALID_INDICATORS:
        problems.append("indicator must be one of %s" % (VALID_INDICATORS,))
    fast = doc.get("fast_burn")
    slow = doc.get("slow_burn")
    for label, value in (("fast_burn", fast), ("slow_burn", slow)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 1:
            problems.append("%s must be a number greater than 1" % label)
    if (isinstance(fast, (int, float)) and isinstance(slow, (int, float))
            and not isinstance(fast, bool) and not isinstance(slow, bool)
            and fast <= slow):
        problems.append("fast_burn must be higher than slow_burn")
    return problems


def allowed_bad_fraction(objective):
    """Fraction of events that may fail while still meeting the objective."""
    return 1.0 - (float(objective) / 100.0)


def error_budget_remaining(objective, total_events, bad_events):
    """Fraction of the error budget left, from 0.0 (spent) to 1.0 (untouched)."""
    if total_events <= 0:
        raise ValueError("total_events must be positive")
    if bad_events < 0:
        raise ValueError("bad_events must not be negative")
    if bad_events > total_events:
        raise ValueError("bad_events cannot exceed total_events")
    allowed = allowed_bad_fraction(objective)
    if allowed <= 0:
        raise ValueError("objective of 100 leaves no error budget")
    observed = float(bad_events) / float(total_events)
    return max(0.0, 1.0 - (observed / allowed))


def burn_rate(objective, total_events, bad_events):
    """How many times faster than sustainable the budget is being spent."""
    if total_events <= 0:
        raise ValueError("total_events must be positive")
    allowed = allowed_bad_fraction(objective)
    if allowed <= 0:
        raise ValueError("objective of 100 leaves no error budget")
    observed = float(bad_events) / float(total_events)
    return observed / allowed


def budget_minutes(objective, window_days):
    """Minutes of full outage the budget permits across the window."""
    return (1.0 - float(objective) / 100.0) * window_days * MINUTES_PER_DAY


def multiwindow_alert(fast_burn, slow_burn, fast_threshold, slow_threshold):
    """Return 'page', 'ticket' or 'ok' from the two burn-rate windows.

    A page needs both windows hot, which is what keeps a short spike from
    waking someone at night. A hot slow window alone opens a ticket.
    """
    if fast_burn >= fast_threshold and slow_burn >= slow_threshold:
        return "page"
    if slow_burn >= slow_threshold:
        return "ticket"
    return "ok"


def evaluate(slo, total_events, bad_events):
    """Evaluate one SLO against observed counts."""
    problems = validate_slo(slo)
    if problems:
        raise ValueError("; ".join(problems))
    fast = burn_rate(slo["objective"], total_events, bad_events)
    return {
        "name": slo["name"],
        "objective": slo["objective"],
        "burn_rate": round(fast, 4),
        "error_budget_remaining": round(error_budget_remaining(slo["objective"], total_events, bad_events), 4),
        "budget_minutes": round(budget_minutes(slo["objective"], slo["window_days"]), 2),
        "decision": multiwindow_alert(fast, fast, slo["fast_burn"], slo["slow_burn"]),
    }


def handle(raw):
    """Entry point: JSON document with an slo block and observed counts.

    Supply either one observed window ({"observed": {...}}) or two
    ({"observed_fast": {...}, "observed_slow": {...}}). Two windows are what
    the page decision is designed for; one window is treated as both.
    """
    try:
        doc = json.loads(raw)
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid JSON"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "document must be a JSON object"}
    problems = validate_slo(doc.get("slo"))
    if problems:
        return {"ok": True, "verdict": "fail", "findings": problems}
    single = doc.get("observed")
    fast_window = doc.get("observed_fast", single)
    slow_window = doc.get("observed_slow", single)
    try:
        result = evaluate(doc["slo"], fast_window["total_events"], fast_window["bad_events"])
        slow_burn = burn_rate(doc["slo"]["objective"], slow_window["total_events"], slow_window["bad_events"])
    except (KeyError, TypeError):
        return {"ok": False, "error": "observed counts need total_events and bad_events"}
    except ValueError as exc:
        return {"ok": False, "error": str(exc)}
    result["slow_burn_rate"] = round(slow_burn, 4)
    result["decision"] = multiwindow_alert(
        result["burn_rate"], slow_burn, doc["slo"]["fast_burn"], doc["slo"]["slow_burn"]
    )
    return {"ok": True, "verdict": "pass", "findings": [], "result": result}


if __name__ == "__main__":
    print(json.dumps(handle(sys.stdin.read()), indent=2, sort_keys=True))
