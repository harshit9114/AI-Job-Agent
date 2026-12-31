from urllib.parse import urlsplit
from timestamp_utils import validate_timestamp


SUPPORTED_PORTALS = {"naukri", "indeed"}

PORTAL_DOMAINS = {
    "naukri": ("naukri.com",),
    "indeed": ("indeed.com", "indeed.co.in")
}


def valid_url(value):

    if not isinstance(value, str):
        return False

    if not value or any(c.isspace() for c in value):
        return False

    if "\\" in value:
        return False

    try:
        parsed = urlsplit(value)

        return (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
        )

    except ValueError:
        return False


def belongs_to_portal(url, site):

    if not valid_url(url):
        return False

    host = urlsplit(url).hostname.lower()

    return any(
        host == domain
        or host.endswith("." + domain)
        for domain in PORTAL_DOMAINS.get(site, ())
    )


def detect_application(job):

    site = str(job.get("site") or "").lower().strip()

    job_url = job.get("job_url") or ""

    direct_url = job.get("job_url_direct") or ""

    verified_url = job.get("verified_job_url") or ""

    result = {
        "job_id": str(job.get("id") or ""),
        "company": job.get("company"),
        "job_title": job.get("title"),
        "site": site,
        "job_url": job_url,
        "job_url_direct": direct_url,
        "verified_job_url": verified_url,
        "posted_at": job.get("posted_at"),
        "application_url": "",
        "application_type": "manual_review",
        "possible_application_type": "unknown",
        "detection_confirmed": False,
        "detection_source": "job_metadata",
        "detection_reason": "",
        "requires_ai": None,
        "requires_browser_inspection": False,
        "human_approval_required": True,
        "submission_allowed": False
    }

    # 1. Validate job identity

    if not result["job_id"]:
        result["detection_reason"] = "Missing job ID"
        return result

    # 2. Reject test jobs

    if job.get("is_test") is not False:
        result["detection_reason"] = "Test or invalid job"
        return result

    # 3. Validate supported portal

    if site not in SUPPORTED_PORTALS:
        result["detection_reason"] = "Unsupported portal"
        return result

    # 4. Recheck job freshness

    timestamp = validate_timestamp(
        job.get("posted_at")
    )

    if not timestamp["eligible"]:
        result["detection_reason"] = (
            "Job expired or timestamp invalid"
        )
        return result

    result["job_age_minutes"] = (
        timestamp["job_age_minutes"]
    )

    # 5. Validate original listing URL

    if not belongs_to_portal(job_url, site):
        result["detection_reason"] = (
            "Original listing URL does not match portal"
        )
        return result

    # 6. Require previously verified vacancy URL

    if not valid_url(verified_url):
        result["detection_reason"] = (
            "Missing valid verified vacancy URL"
        )
        return result

    # 7. INDEED - MANUAL APPLICATION

    if site == "indeed":

        result["application_url"] = job_url

        result["application_type"] = "indeed_manual"

        result["detection_source"] = "workflow_policy"

        result["requires_browser_inspection"] = False

        result["requires_ai"] = False

        result["detection_reason"] = (
            "Indeed job forwarded for human approval "
            "and manual application. No automated "
            "browser login or submission required."
        )

        return result

    # 8. NAUKRI - EXISTING APPLICATION DETECTION

    if direct_url:

        if not valid_url(direct_url):
            result["detection_reason"] = (
                "Invalid direct application URL"
            )
            return result

        if not belongs_to_portal(direct_url, site):

            result["possible_application_type"] = (
                "external_careers"
            )

            result["requires_browser_inspection"] = True

            result["detection_reason"] = (
                "Possible external application URL. "
                "Destination and form require verification."
            )

            return result

   # 9. NAUKRI PORTAL-BASED APPLICATION

    result["application_url"] = job_url

    result["possible_application_type"] = (
        "portal_apply"
    )

    result["requires_browser_inspection"] = True

    result["detection_reason"] = (
        "Portal application detected. "
        "One-click submission or screening questions "
        "cannot be confirmed from metadata alone."
    )

    return result