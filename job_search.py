import json
import pandas as pd

from portal_search import (
    search_portal,
    JOB_PORTALS,
    JOB_ROLES
)

from timestamp_utils import validate_timestamp
def search_jobs():
    all_jobs = []
    for site in JOB_PORTALS:
        for role in JOB_ROLES:
            print(f"Searching {site}: {role}")
            try:
                jobs = search_portal(site, role)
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
    # Convert Pandas values into JSON-safe values
    records = json.loads(
        final_jobs.to_json(
            orient="records",
            date_format="iso"
        )
    )
    eligible_jobs = []
    for job in records:
        timestamp = validate_timestamp(
            job.get("posted_at")
        )
        if not timestamp["eligible"]:
            continue
        if not job.get("id"):
            continue
        if not job.get("job_url"):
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
            "is_test": False
        }

        eligible_jobs.append(job_data)
        
    eligible_jobs.sort(
        key=lambda job: job["job_age_minutes"]
    )
    print("Total eligible jobs:", len(eligible_jobs))
    return eligible_jobs