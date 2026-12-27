from datetime import datetime, timezone, timedelta
import re

MAX_JOB_AGE_MINUTES = 55


def validate_timestamp(raw_time, observed_at=None,
                       relative_time_reliable=False):

    result = {
        "raw_posted_time": raw_time,
        "date_posted": None,
        "job_age_minutes": None,
        "maximum_possible_age_minutes": None,
        "timestamp_source": None,
        "timestamp_is_estimated": False,
        "eligible": False,
        "reason": ""
    }

    now = datetime.now(timezone.utc)

    if observed_at is None:
        observed_at = now

    if (
        observed_at.tzinfo is None
        or observed_at.utcoffset() is None
        or observed_at > now
    ):
        result["reason"] = "Invalid observation time"
        return result

    if not isinstance(raw_time, str) or not raw_time.strip():
        result["reason"] = "Missing posting timestamp"
        return result

    text = raw_time.strip().lower()

    # Method 1: Exact ISO publication timestamp

    posted_at = None

    try:
        if "T" in raw_time.upper() or " " in raw_time:
            parsed = datetime.fromisoformat(
                raw_time.strip().replace("Z", "+00:00")
            )

            if (
                parsed.tzinfo is not None
                and parsed.utcoffset() is not None
            ):
                posted_at = parsed.astimezone(timezone.utc)
                result["timestamp_source"] = "absolute_timestamp"

    except ValueError:
        pass

    # Method 2: Relative posting time

    if posted_at is None:

        match = re.fullmatch(
            r"(\d+)\s*(minute|minutes|min|mins|"
            r"hour|hours|hr|hrs)\s+ago",
            text
        )

        if not match:
            result["reason"] = "Unknown or imprecise timestamp"
            return result

        if not relative_time_reliable:
            result["reason"] = "Relative time precision not verified"
            return result

        amount = int(match.group(1))
        unit = match.group(2)

        multiplier = 60 if unit.startswith("h") else 1
        minutes = amount * multiplier

        if minutes > MAX_JOB_AGE_MINUTES:
            result["reason"] = "Job exceeds maximum age"
            return result

        posted_at = observed_at - timedelta(minutes=minutes)

        result["timestamp_source"] = "relative_posting_time"
        result["timestamp_is_estimated"] = True

    # Method 3: Calculate and validate age

    age = (now - posted_at).total_seconds() / 60

    maximum_age = age

    # Conservative allowance for minute rounding
    if result["timestamp_is_estimated"]:
        maximum_age += 1

    result["date_posted"] = posted_at.isoformat()
    result["job_age_minutes"] = round(age, 2)
    result["maximum_possible_age_minutes"] = round(maximum_age, 2)

    if posted_at > observed_at or age < 0:
        result["reason"] = "Future timestamp"

    elif maximum_age > MAX_JOB_AGE_MINUTES:
        result["reason"] = "Job exceeds maximum age"

    else:
        result["eligible"] = True
        result["reason"] = "Job is within allowed age"

    return result