"""
Email Scraper — Extracts email addresses from a business website.
Visits the homepage and common contact pages, then scans for emails using regex.
"""

import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


# Regex for matching email addresses
EMAIL_REGEX = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    re.IGNORECASE,
)

# Common pages where contact info lives
CONTACT_PATHS = [
    "/",
    "/contact",
    "/contact-us",
    "/about",
    "/about-us",
    "/impressum",
]

# Emails to ignore (generic/platform addresses)
IGNORED_DOMAINS = {
    "example.com",
    "sentry.io",
    "wixpress.com",
    "wordpress.org",
    "w3.org",
    "schema.org",
    "googleapis.com",
    "google.com",
    "facebook.com",
    "twitter.com",
    "instagram.com",
    "yourdomain.com",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml",
}


def scrape_emails_from_website(url: str, timeout: int = 10) -> list[str]:
    """
    Given a website URL, visit common pages and extract unique email addresses.

    Args:
        url: The base website URL (e.g., "https://example.com")
        timeout: HTTP request timeout in seconds

    Returns:
        A sorted list of unique, filtered email addresses found.
    """
    if not url or url.strip() == "":
        return []

    # Normalize URL
    base_url = url.strip()
    if not base_url.startswith("http"):
        base_url = "https://" + base_url
    # Remove trailing slash for consistency
    base_url = base_url.rstrip("/")

    found_emails = set()

    for path in CONTACT_PATHS:
        target_url = urljoin(base_url + "/", path.lstrip("/"))
        try:
            response = requests.get(target_url, headers=HEADERS, timeout=timeout, allow_redirects=True)
            if response.status_code != 200:
                continue

            # Extract from raw HTML text (catches mailto: links and visible text)
            raw_emails = EMAIL_REGEX.findall(response.text)
            for email in raw_emails:
                email_lower = email.lower()
                domain = email_lower.split("@")[1] if "@" in email_lower else ""

                # Filter out junk
                if domain in IGNORED_DOMAINS:
                    continue
                if any(ext in domain for ext in [".png", ".jpg", ".gif", ".svg", ".css", ".js"]):
                    continue

                found_emails.add(email_lower)

            # Also pull from mailto: links explicitly
            soup = BeautifulSoup(response.text, "lxml")
            for a_tag in soup.find_all("a", href=True):
                href = a_tag["href"]
                if href.startswith("mailto:"):
                    mail = href.replace("mailto:", "").split("?")[0].strip().lower()
                    if EMAIL_REGEX.match(mail):
                        domain = mail.split("@")[1]
                        if domain not in IGNORED_DOMAINS:
                            found_emails.add(mail)

        except Exception:
            continue

    return sorted(found_emails)


def scrape_emails_batch(businesses: list[dict]) -> list[dict]:
    """
    Enrich a list of business dicts with email addresses scraped from their websites.
    Modifies items in-place and returns the list.
    """
    for biz in businesses:
        website = biz.get("website", "")
        if website:
            emails = scrape_emails_from_website(website)
            biz["email"] = ", ".join(emails) if emails else ""
        else:
            biz["email"] = ""
    return businesses
