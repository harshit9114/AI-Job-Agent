import json
import re
import pandas as pd

from urllib.parse import urlparse, unquote
from portal_search import search_portal, JOB_PORTALS
from timestamp_utils import validate_timestamp


def check_experience(job):

    title = str(job.get("title") or "").lower()
    description = str(job.get("description") or "")
    url = str(job.get("job_url") or "")

    description = description.replace("–", "-")
    description = description.replace("—", "-")
    description = description.replace("**", "")

    # Check clearly senior job titles
    senior_pattern = (
        r"\b(senior|sr\.?|principal|lead|"
        r"staff engineer|engineering manager|"
        r"software architect)\b"
    )

    if re.search(senior_pattern, title):
        return False, "Senior-level job title"

    # Collect experience requirements
    requirements = []

    # Extract experience from Naukri job URL
    hostname = urlparse(url).hostname or ""

    if (
        hostname == "naukri.com"
        or hostname.endswith(".naukri.com")
    ):

        path = unquote(urlparse(url).path)

        match = re.search(
            r"-(\d+)-to-(\d+)-years?(?:-|/|$)",
            path,
            re.IGNORECASE
        )

        if match:

            minimum = int(match.group(1))
            maximum = int(match.group(2))

            if minimum <= maximum:
                requirements.append((
                    minimum * 12,
                    "Naukri experience range"
                ))

    # Check explicit experience requirement lines
    for line in description.splitlines():

        line = line.strip().lower()

        # Preferred experience is not mandatory
        if re.search(
            r"\b(preferred|desirable|optional|"
            r"nice to have|good to have|"
            r"advantage|not required)\b",
            line
        ):
            continue

        # Only inspect explicit experience statements
        if not re.search(
            r"\b(experience|experienced)\b",
            line
        ):
            continue

        # Avoid treating general skill descriptions
        # as mandatory numerical requirements
        explicit = re.search(
            r"^(?:[-*•]\s*)?"
            r"(?:required\s+|minimum\s+|"
            r"total\s+|professional\s+|"
            r"work\s+|relevant\s+)?"
            r"experience\s*:",
            line
        )

        mandatory = re.search(
            r"\b(minimum|at least|must have|"
            r"mandatory|required)\b",
            line
        )

        if not explicit and not mandatory:
            continue

        # Experience ranges: 0-2 years, 2-5 years
        range_match = re.search(
            r"(\d+(?:\.\d+)?)\s*"
            r"(?:-|to)\s*"
            r"(\d+(?:\.\d+)?)\s*"
            r"(years?|yrs?|months?)\b",
            line
        )

        if range_match:

            minimum = float(range_match.group(1))
            maximum = float(range_match.group(2))
            unit = range_match.group(3)

            if minimum <= maximum:

                multiplier = (
                    1 if unit.startswith("month")
                    else 12
                )

                requirements.append((
                    minimum * multiplier,
                    "Job description experience range"
                ))

            continue

        # Upper limits do not establish a minimum
        if re.search(
            r"\b(up to|maximum|at most|"
            r"less than|no more than)\b",
            line
        ):
            continue

        # Single requirements: 2 years, 1+ years
        single_match = re.search(
            r"(\d+(?:\.\d+)?)\s*\+?\s*"
            r"(years?|yrs?|months?)\b",
            line
        )

        if single_match:

            minimum = float(single_match.group(1))
            unit = single_match.group(2)

            multiplier = (
                1 if unit.startswith("month")
                else 12
            )

            requirements.append((
                minimum * multiplier,
                "Job description experience requirement"
            ))

    # Explicit fresher wording
    fresher_allowed = re.search(
        r"\b(freshers? (?:are )?welcome|"
        r"freshers? (?:can|may) apply|"
        r"no experience required|"
        r"no prior experience required)\b",
        description,
        re.IGNORECASE
    )

    positive = [
        (months, source)
        for months, source in requirements
        if months > 0
    ]

    zero_allowed = any(
        months == 0
        for months, source in requirements
    )

    # Conflicting requirements need AI review
    if positive and (zero_allowed or fresher_allowed):
        return True, "Conflicting experience - AI review"

    # Reject clear positive minimum experience
    if positive:

        months, source = positive[0]

        return False, (
            f"{source}: minimum {months:g} months"
        )

    if zero_allowed or fresher_allowed:
        return True, "Zero experience allowed"

    return True, "Experience unclear - AI review"


def search_jobs(search_queries):

    all_jobs = []

    for site in JOB_PORTALS:

        for query in search_queries:

            print(f"\nSearching {site}: {query}")

            try:

                jobs = search_portal(site, query)

                if not jobs.empty:
                    all_jobs.append(jobs)

            except Exception as error:

                print(f"{site} search failed: {error}")

    if not all_jobs:
        return []

    final_jobs = pd.concat(
        all_jobs,
        ignore_index=True
    )

    final_jobs = final_jobs.drop_duplicates(
        subset=["job_url"]
    )

    records = json.loads(
        final_jobs.to_json(
            orient="records",
            date_format="iso"
        )
    )

    eligible_jobs = []
    experience_rejected = 0

    for job in records:

        timestamp = validate_timestamp(
            job.get("posted_at")
        )

        if not timestamp["eligible"]:
            continue

        if not job.get("id") or not job.get("job_url"):
            continue

        # NEW: Experience eligibility pre-filter
        experience_allowed, experience_reason = (
            check_experience(job)
        )

        if not experience_allowed:

            experience_rejected += 1

            print(
                "EXPERIENCE REJECTED:",
                job.get("title"),
                "|",
                experience_reason
            )

            continue

        job_data = {
            "id": str(job["id"]),
            "title": job.get("title"),
            "company": job.get("company"),
            "location": job.get("location"),
            "site": job.get("site"),
            "date_posted": timestamp["date_posted"],
            "posted_at": timestamp["date_posted"],
            "job_age_minutes": timestamp["job_age_minutes"],
            "description": job.get("description"),
            "job_url": job.get("job_url"),
            "job_url_direct": job.get("job_url_direct"),
            "job_type": job.get("job_type"),
            "is_remote": job.get("is_remote"),
            "applicant_count": job.get("applicant_count"),
            "experience_precheck": experience_reason,
            "is_test": False
        }

        eligible_jobs.append(job_data)

    # Final timestamp check after processing
    eligible_jobs = [
        job for job in eligible_jobs
        if validate_timestamp(job["posted_at"])["eligible"]
    ]

    eligible_jobs.sort(
        key=lambda job: job["job_age_minutes"]
    )

    print("\nExperience rejected:", experience_rejected)

    print(
        "Jobs remaining for AI matching:",
        len(eligible_jobs)
    )

    for job in eligible_jobs:

        print("\n" + "=" * 60)
        print("Title:", job["title"])
        print("Company:", job["company"])
        print("Platform:", job["site"])
        print("Location:", job["location"])
        print("Age:", job["job_age_minutes"], "minutes")
        print("Experience:", job["experience_precheck"])
        print("Job Link:", job["job_url"])
        print("Direct Apply:", job["job_url_direct"])

    return eligible_jobs