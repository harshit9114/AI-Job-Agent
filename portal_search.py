from jobspy import scrape_jobs
import pandas as pd
from timestamp_utils import validate_timestamp


JOB_ROLES = [
    "Software Developer",
    "MERN Stack Developer",
    "Frontend Developer",
    "Backend Developer",
    "Software Engineer",
    "Web Developer Intern",
    "Full Stack Developer"
]

JOB_PORTALS = [
    "naukri",
    "indeed"
]


def search_portal(site_name, job_role):

    jobs = scrape_jobs(
        site_name=[site_name],
        search_term=job_role,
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


if __name__ == "__main__":

    all_jobs = []

    for site in JOB_PORTALS:

        for role in JOB_ROLES:

            print(f"\nSearching {site}: {role}")

            try:

                jobs = search_portal(site, role)

                print("Eligible jobs found:", len(jobs))

                if not jobs.empty:
                    all_jobs.append(jobs)

            except Exception as error:

                print(f"{site} failed: {error}")

    if all_jobs:

        final_jobs = pd.concat(
            all_jobs,
            ignore_index=True
        )

        final_jobs = final_jobs.drop_duplicates(
            subset=["job_url"]
        )

        # Recheck age after all searches finish
        final_jobs = final_jobs.copy()

        final_jobs["timestamp_check"] = (
            final_jobs["posted_at"].apply(validate_timestamp)
        )

        final_jobs = final_jobs[
            final_jobs["timestamp_check"].apply(
                lambda result: result["eligible"]
            )
        ].copy()

        final_jobs["job_age_minutes"] = (
            final_jobs["timestamp_check"].apply(
                lambda result: result["job_age_minutes"]
            )
        )

        final_jobs = final_jobs.sort_values(
            by="job_age_minutes",
            ascending=True
        )

        print("\nTotal eligible unique jobs:", len(final_jobs))

        for index, job in final_jobs.iterrows():

            print("\n" + "=" * 70)

            print("Platform:", job.get("site"))
            print("Job Title:", job.get("title"))
            print("Company:", job.get("company"))
            print("Location:", job.get("location"))
            print("Posted Date:", job.get("date_posted"))
            print("Exact Timestamp:", job.get("posted_at"))
            print("Job Age (Minutes):", job.get("job_age_minutes"))
            print("Job Link:", job.get("job_url"))
            print("Direct Apply Link:", job.get("job_url_direct"))

            print("=" * 70)

    else:

        print("\nNo eligible jobs found within 55 minutes.")