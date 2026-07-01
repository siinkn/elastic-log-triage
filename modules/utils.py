from datetime import datetime, timedelta, timezone
import sys

try:
    import yaml
except ImportError:
    sys.exit("PyYAML is required. Install with: pip install pyyaml --break-system-packages")

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None


TS_FMT = "%Y-%m-%d %H:%M:%S"


def load_config(path):
    with open(path) as f:
        return yaml.safe_load(f)


def get_tz(name):
    if not name or name.upper() == "UTC" or ZoneInfo is None:
        return timezone.utc
    return ZoneInfo(name)


def parse_ts(s, tz):
    """Parse 'YYYY-MM-DD HH:MM:SS' in the given tz -> aware datetime."""
    try:
        dt = datetime.strptime(s.strip(), TS_FMT)
    except ValueError:
        sys.exit(
            f"Bad timestamp '{s}'. Expected format: {TS_FMT} "
            "(e.g. 2026-06-29 14:00:00)"
        )
    return dt.replace(tzinfo=tz)


def to_epoch_ms(dt):
    return int(dt.astimezone(timezone.utc).timestamp() * 1000)


def resolve_windows(args, cfg, tz):
    custom = [
        args.current_start,
        args.current_end,
        args.prior_start,
        args.prior_end,
    ]

    if any(custom) and not all(custom):
        sys.exit(
            "Custom mode needs all four of "
            "--current-start/-end and --prior-start/-end."
        )

    if all(custom):
        cur = (
            parse_ts(args.current_start, tz),
            parse_ts(args.current_end, tz),
        )
        pri = (
            parse_ts(args.prior_start, tz),
            parse_ts(args.prior_end, tz),
        )
        mode = "custom"
    else:
        hours = float(cfg.get("window", {}).get("default_hours", 2))
        now = datetime.now(tz)

        cur = (
            now - timedelta(hours=hours),
            now,
        )

        pri = (
            now - timedelta(hours=2 * hours),
            now - timedelta(hours=hours),
        )

        mode = "default"

    for start, end in (cur, pri):
        if end <= start:
            sys.exit("Each window's end must be after its start.")

    return mode, cur, pri
