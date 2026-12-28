from jobspy import scrape_jobs
import pandas as pd
from timestamp_utils import validate_timestamp


JOB_PORTALS = [
    "naukri",
    "indeed"
]


def search_portal(site_name, search_query):

    jobs = scrape_jobs(
        site_name=[site_name],
        search_term=search_query,
        location="India",
        country_indeed="India",
        results_wanted=20,
        hours_old=1
    )

    print("Raw jobs found:", len(jobs))

    if jobs.attrs.get("errors"):
        print("Portal errors:", jobs.attrs["errors"])

    eligible_jobs = []

    for _, job in jobs.iterrows():

        raw_timestamp = job.get("posted_at")

        timestamp = validate_timestamp(raw_timestamp)

        if not timestamp["eligible"]:

            print(
                "Rejected:",
                job.get("title"),
                "|",
                timestamp["reason"]
            )

            continue

        job_data = job.to_dict()

        job_data["posted_at"] = timestamp["date_posted"]
        job_data["job_age_minutes"] = timestamp["job_age_minutes"]
        job_data["timestamp_eligible"] = True

        eligible_jobs.append(job_data)

    return pd.DataFrame(eligible_jobs)