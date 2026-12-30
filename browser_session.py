from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse


BASE_DIR = Path(__file__).resolve().parent

SESSION_DIR = BASE_DIR / "browser_sessions"

PORTALS = {
    "naukri": "https://www.naukri.com/",
    "indeed": "https://in.indeed.com/"
}


def setup_browser_session(site):

    if site not in PORTALS:
        raise ValueError("Unsupported job portal")

    profile_dir = SESSION_DIR / site

    profile_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    with sync_playwright() as playwright:

        context = playwright.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            headless=False,
            viewport=None
        )

        try:

            page = (
                context.pages[0]
                if context.pages
                else context.new_page()
            )

            page.goto(
                PORTALS[site],
                wait_until="domcontentloaded",
                timeout=60000
            )

            print("\nPortal:", site)
            print("Log in manually using the browser.")
            print("Complete any verification manually.")
            print("Do not click Apply.")

            input(
                "\nAfter completing login, "
                "press Enter here to save and close: "
            )

        finally:

            context.close()

        print("\nBrowser profile saved.")
        print("Profile location:", profile_dir)
        print("Login persistence must be checked separately.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "site",
        choices=["naukri", "indeed"]
    )

    args = parser.parse_args()

    setup_browser_session(args.site)