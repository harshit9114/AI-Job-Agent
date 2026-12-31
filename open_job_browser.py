import webbrowser
import argparse
from urllib.parse import urlsplit


def open_indeed_job(job_url):

    try:

        parsed = urlsplit(job_url)
        host = parsed.hostname or ""

        allowed_domains = (
            "indeed.com",
            "indeed.co.in"
        )

        valid_domain = any(
            host == domain
            or host.endswith("." + domain)
            for domain in allowed_domains
        )

        if (
            parsed.scheme != "https"
            or not valid_domain
            or parsed.username is not None
            or parsed.password is not None
            or parsed.port not in (None, 443)
            or any(c.isspace() for c in job_url)
            or "\\" in job_url
        ):
            raise ValueError("Invalid Indeed URL")

        opened = webbrowser.open(
            job_url,
            new=2
        )

        return {
            "site": "indeed",
            "job_url": job_url,
            "browser_open_requested": opened,
            "application_type": "manual_review",
            "human_approval_required": True,
            "submission_allowed": False,
            "application_submitted": False
        }

    except Exception as error:

        return {
            "browser_open_requested": False,
            "error": str(error),
            "submission_allowed": False,
            "application_submitted": False
        }


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument("job_url")

    args = parser.parse_args()

    result = open_indeed_job(args.job_url)

    print(result)
    