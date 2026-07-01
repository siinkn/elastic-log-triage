import math


def is_significant(prior, current, th):
    """Return (significant, percent_increase) for a recurring error."""
    delta = current - prior
    pct = (delta / prior * 100.0) if prior > 0 else float("inf")

    if delta <= 0:
        return False, pct

    mode = th.get("mode", "hybrid")

    if mode == "simple_pct":
        return pct >= th.get("pct_increase", 30), pct

    if mode == "poisson":
        z = th.get("poisson_z", 3.0)
        return current >= prior + z * math.sqrt(prior), pct

    # hybrid (default)
    return (
        pct >= th.get("pct_increase", 30)
        and delta >= th.get("min_abs_delta", 10)
    ), pct


def rule_label(th):
    mode = th.get("mode", "hybrid")

    if mode == "simple_pct":
        return f"simple_pct (≥{th.get('pct_increase', 30)}%)"

    if mode == "poisson":
        return f"poisson (z={th.get('poisson_z', 3.0)})"

    return (
        f"hybrid (≥{th.get('pct_increase', 30)}% "
        f"and ≥{th.get('min_abs_delta', 10)} abs)"
    )


def fmt_window(start_dt, end_dt):
    return {
        "start": start_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "end": end_dt.strftime("%Y-%m-%d %H:%M:%S"),
        "tz": str(start_dt.tzinfo),
    }


def compare_windows(
    service,
    mode,
    cs,
    ce,
    ps,
    pe,
    current,
    prior,
    th,
):
    min_new = int(th.get("min_new_count", 1))

    new_errors = []
    recurring_sig = []
    suppressed_recurring = 0

    for err, cnt in current.items():

        if err not in prior:

            if cnt >= min_new:
                new_errors.append({
                    "error": err,
                    "count": cnt,
                })

        else:

            sig, pct = is_significant(
                prior[err],
                cnt,
                th,
            )

            if sig:
                recurring_sig.append({
                    "error": err,
                    "prior": prior[err],
                    "current": cnt,
                    "delta": cnt - prior[err],
                    "pct_increase": round(pct, 1),
                })

            else:
                suppressed_recurring += 1

    resolved = sum(
        1
        for err in prior
        if err not in current
    )

    new_errors.sort(
        key=lambda x: x["count"],
        reverse=True,
    )

    recurring_sig.sort(
        key=lambda x: (
            x["pct_increase"],
            x["delta"],
        ),
        reverse=True,
    )

    out = {
        "service": service,
        "mode": mode,
        "threshold": {
            "mode": th.get("mode", "hybrid"),
            "rule": rule_label(th),
            "min_new_count": min_new,
        },
        "windows": {
            "current": fmt_window(cs, ce),
            "prior": fmt_window(ps, pe),
        },
        "new_errors": new_errors,
        "recurring_significant": recurring_sig,
        "suppressed": {
            "recurring_flat_or_below_threshold": suppressed_recurring,
            "resolved": resolved,
        },
        "totals": {
            "current_distinct": len(current),
            "prior_distinct": len(prior),
        },
    }

    if mode == "custom":
        cur_len = (ce - cs).total_seconds()
        pri_len = (pe - ps).total_seconds()

        if cur_len and abs(cur_len - pri_len) / cur_len > 0.05:
            out["window_length_warning"] = (
                "Windows differ in length; raw count comparison "
                "is skewed because counts scale with duration."
            )

    return out
