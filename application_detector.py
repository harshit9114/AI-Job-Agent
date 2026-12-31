from pathlib import Path
from threading import Lock
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
from timestamp_utils import validate_timestamp


SUPPORTED_PORTALS = {"naukri", "indeed"}

PORTAL_DOMAINS = {
    "naukri": ("naukri.com",),
    "indeed": ("indeed.com", "indeed.co.in")
}

NAUKRI_PROFILE = (
    Path(__file__).resolve().parent
    / "browser_sessions"
    / "naukri"
)

BROWSER_LOCK = Lock()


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


# NAUKRI BROWSER INSPECTION

def inspect_naukri_listing(job_url, debug=False):

    result = {
        "browser_inspection_completed": False,
        "browser_page_url": "",
        "browser_page_title": "",
        "visible_application_controls": [],
        "inspection_reason": ""
    }

    if not belongs_to_portal(job_url, "naukri"):

        result["inspection_reason"] = "Invalid Naukri URL"

        return result

    if not NAUKRI_PROFILE.is_dir():

        result["inspection_reason"] = (
            "Naukri browser profile missing"
        )

        return result

    if not BROWSER_LOCK.acquire(blocking=False):

        result["inspection_reason"] = (
            "Naukri browser is already busy"
        )

        return result

    try:

        with sync_playwright() as playwright:

            context = (
                playwright.chromium.launch_persistent_context(
                    user_data_dir=str(NAUKRI_PROFILE),
                    headless=False,
                    viewport=None
                )
            )

            try:

                page = (
                    context.pages[0]
                    if context.pages
                    else context.new_page()
                )

                page.goto(
                    job_url,
                    wait_until="domcontentloaded",
                    timeout=30000
                )

                page.locator("body").wait_for(
                    timeout=10000
                )

                page.wait_for_timeout(5000)

                if debug:

                    input(
                        "\nInspect the browser page "
                        "without clicking Apply.\n"
                        "Press Enter in this terminal "
                        "to continue: "
                    )

                result["browser_page_url"] = page.url

                result["browser_page_title"] = page.title()

                if not belongs_to_portal(
                    page.url,
                    "naukri"
                ):

                    result["inspection_reason"] = (
                        "Unexpected external destination"
                    )

                    return result

                controls = page.locator(
                    "button, a, [role='button'], "
                    "input[type='submit'], "
                    "input[type='button']"
                ).evaluate_all("""
                    elements => elements
                        .filter(element => {
                            const style = getComputedStyle(element);

                            return (
                                element.getClientRects().length > 0 &&
                                style.visibility !== "hidden" &&
                                style.display !== "none"
                            );
                        })
                        .map(element => (
                            element.innerText ||
                            element.getAttribute("aria-label") ||
                            element.value ||
                            ""
                        ).trim())
                        .filter(text =>
                            /^(apply|applied|apply on company website|apply on company site|apply on employer website|login to apply|register to apply)$/i
                                .test(text)
                        )
                """)
                result["visible_application_controls"] = (
                    list(dict.fromkeys(controls))[:20]
                )

                result["browser_inspection_completed"] = True

                result["inspection_reason"] = (
                    "Page inspected without clicking "
                    "application controls"
                )

            finally:

                try:

                    context.close()

                except Exception:

                    pass

    except Exception as error:

        result["inspection_reason"] = (
            "Browser inspection failed: "
            + type(error).__name__
        )

    finally:

        BROWSER_LOCK.release()

    return result


# MAIN APPLICATION DETECTOR

def detect_application(job):

    site = str(
        job.get("site") or ""
    ).lower().strip()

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

        "browser_inspection_completed": False,
        "browser_page_url": "",
        "browser_page_title": "",
        "visible_application_controls": [],
        "inspection_reason": "",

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

    # 4. Recheck timestamp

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

    # 5. Validate original job URL

    if not belongs_to_portal(job_url, site):

        result["detection_reason"] = (
            "Original listing URL does not match portal"
        )

        return result

    # 6. Require verified vacancy URL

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
            "Indeed job forwarded to Telegram "
            "for manual application. "
            "No automated browser login required."
        )

        return result

    # 8. NAUKRI - VALIDATE APPLICATION METADATA

    if direct_url and not valid_url(direct_url):

        result["detection_reason"] = (
            "Invalid direct application URL"
        )

        return result

    result["application_url"] = job_url

    result["requires_browser_inspection"] = True

    if direct_url and not belongs_to_portal(
        direct_url,
        site
    ):

        result["possible_application_type"] = (
            "external_careers"
        )

    else:

        result["possible_application_type"] = (
            "portal_apply"
        )

    # 9. NAUKRI - BROWSER INSPECTION

    inspection = inspect_naukri_listing(job_url)

    result.update(inspection)

    # 10. Handle browser inspection failure

    if not inspection["browser_inspection_completed"]:

        result["detection_reason"] = (
            inspection["inspection_reason"]
        )

        return result

    result["detection_source"] = "browser_inspection"

    # 11. Recheck freshness after browser inspection

    timestamp = validate_timestamp(
        job.get("posted_at")
    )

    if not timestamp["eligible"]:

        result["detection_reason"] = (
            "Job expired during browser inspection"
        )

        return result

    result["job_age_minutes"] = (
        timestamp["job_age_minutes"]
    )

    # 12. Record visible application evidence

    if not result["visible_application_controls"]:

        result["detection_reason"] = (
            "No visible application controls found"
        )

        return result

        # 13. Classify application type

    controls = {
        " ".join(text.lower().split())
        for text in result["visible_application_controls"]
        if isinstance(text, str)
    }

    external_controls = {
        "apply on company website",
        "apply on company site",
        "apply on employer website"
    }

    external_found = bool(
        controls.intersection(external_controls)
    )

    apply_found = "apply" in controls

    applied_found = "applied" in controls

    # Conflicting application controls

    if (
        (applied_found and (apply_found or external_found))
        or (apply_found and external_found)
    ):

        result["detection_reason"] = (
            "Conflicting application controls. "
            "Manual review required."
        )

        return result

    # Already applied

    if applied_found:

        result["application_type"] = "manual_review"

        result["possible_application_type"] = "already_applied"

        result["detection_confirmed"] = True

        result["requires_ai"] = False

        result["requires_browser_inspection"] = False

        result["detection_reason"] = (
            "Already applied. Skip duplicate application."
        )

        return result

    # External careers website

    if external_found:

        result["application_type"] = "external_careers"

        result["possible_application_type"] = "external_careers"

        result["detection_confirmed"] = True

        result["requires_ai"] = None

        result["requires_browser_inspection"] = True

        result["detection_reason"] = (
            "External application control detected. "
            "Destination requires verification."
        )

        return result

    # Normal Naukri application

    if apply_found:

        result["application_type"] = "manual_review"

        result["possible_application_type"] = "portal_apply"

        result["detection_confirmed"] = False

        result["requires_ai"] = None

        result["requires_browser_inspection"] = True

        result["detection_reason"] = (
            "Internal Naukri application detected. "
            "Direct application or screening questions "
            "can only be confirmed after an authorized click."
        )

        return result

    # Login required

    if controls.intersection({
        "login to apply",
        "register to apply"
    }):

        result["detection_reason"] = (
            "Naukri login or registration required."
        )

        return result

    # Unknown application method

    result["detection_reason"] = (
        "Application type could not be confirmed. "
        "Manual review required."
    )

    return result