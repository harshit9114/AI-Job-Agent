from pathlib import Path
from playwright.sync_api import sync_playwright, Error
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

    profile_dir = SESSION_DIR / (
        "indeed_chrome" if site == "indeed" else site
    )

    profile_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    with sync_playwright() as playwright:

        browser_options = {
            "user_data_dir": str(profile_dir),
            "headless": False,
            "viewport": None
        }

        if site == "indeed":
            browser_options["channel"] = "chrome"
            browser_options["chromium_sandbox"] = True

        context = playwright.chromium.launch_persistent_context(
            **browser_options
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

            print(
                "Browser:",
                "Google Chrome" if site == "indeed"
                else "Chromium"
            )

            print("Log in manually using the browser.")
            print("Complete any verification manually.")
            print("Do not click Apply.")
            print("Do not close the browser manually.")

            input(
                "\nAfter completing login, "
                "press Enter here to save and close: "
            )

        finally:

            try:

                context.close()

                print("\nBrowser closed successfully.")

            except Error as error:

                if (
                    "has been closed" in str(error)
                    or "Target closed" in str(error)
                ):

                    print("\nBrowser was already closed.")

                else:

                    raise

        print("\nBrowser session setup finished.")
        print("Profile location:", profile_dir)
        print("Login persistence must be verified.")


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "site",
        choices=["naukri", "indeed"]
    )

    args = parser.parse_args()

    setup_browser_session(args.site)