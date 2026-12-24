"""SSRF-safe, robots.txt-respecting official university source checker."""

from datetime import datetime, timezone
from urllib.parse import urlparse

from bs4 import BeautifulSoup
import requests
from sqlalchemy.orm import Session

from app.core.ssrf import UnsafeURLError, is_allowed_by_robots, validate_public_url
from app.models.verification import OfficialSource

USER_AGENT = "CampusSealBot/1.0 (+Academic-Document-Authenticity-Verifier)"


def check_official_source(db: Session, source: OfficialSource, timeout: int = 8) -> OfficialSource:
    """Safely check availability and extract title/summary from a public official page.

    Never bypasses login portals, CAPTCHA, or robots.txt. If unreachable, marks
    status as `unreachable` rather than claiming the source or document is fake.
    """
    source.last_checked_at = datetime.now(timezone.utc)
    try:
        safe_url = validate_public_url(source.url)
    except UnsafeURLError as exc:
        source.availability_status = "error"
        source.http_status = None
        source.extracted_summary = f"Blocked by SSRF protection: {exc}"
        db.commit()
        return source

    if not is_allowed_by_robots(safe_url, USER_AGENT):
        source.availability_status = "blocked_robots"
        source.http_status = None
        source.extracted_summary = "Skipped automatic fetch in compliance with robots.txt."
        db.commit()
        return source

    try:
        resp = requests.get(
            safe_url,
            timeout=timeout,
            headers={"User-Agent": USER_AGENT},
            allow_redirects=True,
        )
        source.http_status = resp.status_code
        final_domain = (urlparse(resp.url).hostname or source.domain).lower()
        if final_domain:
            source.domain = final_domain

        if 200 <= resp.status_code < 400:
            source.availability_status = "reachable"
            soup = BeautifulSoup(resp.text[:150000], "html.parser")
            if soup.title and soup.title.string:
                source.page_title = soup.title.string.strip()[:290]
            meta_desc = soup.find("meta", attrs={"name": "description"})
            if meta_desc and meta_desc.get("content"):
                source.extracted_summary = str(meta_desc["content"]).strip()[:500]
        else:
            source.availability_status = "unreachable"
    except requests.RequestException as exc:
        source.availability_status = "unreachable"
        source.http_status = None
        source.extracted_summary = (
            f"Website could not be checked right now ({type(exc).__name__})."
        )[:500]

    db.commit()
    db.refresh(source)
    return source
