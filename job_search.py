from datetime import datetime, timezone

def search_jobs():
    jobs = [
        {
            "id": "test-012",
            "title": "Software Developer Intern",
            "company": "Demo Company",
            "location": "Bengaluru",
            "site": "linkedin",
            "date_posted": datetime.now(timezone.utc).isoformat(),
            "description": "Looking for a fresher with Java, React and SQL skills.",
            "job_url": "https://example.com/jobs/1",
            "applicant_count": None,
            "is_test": True
        }
    ]

    return jobs