from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup


MAX_PAGE_BYTES = 2_000_000
MAX_TEXT_CHARACTERS = 50_000
MAX_REDIRECTS = 3


@dataclass
class LivePage:
    url: str
    title: str
    text: str
    fetched_at: str


def is_allowed_clarkson_url(url: str) -> bool:
    parsed_url = urlparse(url)
    hostname = (parsed_url.hostname or "").lower()

    return (
        parsed_url.scheme == "https"
        and (
            hostname == "clarkson.edu"
            or hostname.endswith(".clarkson.edu")
        )
    )


def extract_page_text(html: str) -> tuple[str, str]:
    soup = BeautifulSoup(html, "html.parser")

    title = (
        soup.title.get_text(" ", strip=True)
        if soup.title
        else "Clarkson University"
    )

    for element in soup.select(
        "script, style, noscript, svg, nav, footer, form"
    ):
        element.decompose()

    content = (
        soup.find("main")
        or soup.find("article")
        or soup.body
    )

    if content is None:
        return title, ""

    lines = [
        line.strip()
        for line in content.get_text("\n").splitlines()
        if line.strip()
    ]

    cleaned_lines: list[str] = []

    for line in lines:
        if not cleaned_lines or line != cleaned_lines[-1]:
            cleaned_lines.append(line)

    text = "\n".join(cleaned_lines)

    return title, text[:MAX_TEXT_CHARACTERS]


async def fetch_live_clarkson_page(url: str) -> LivePage:
    if not is_allowed_clarkson_url(url):
        raise ValueError(
            "Only official HTTPS Clarkson University URLs are allowed"
        )

    current_url = url

    async with httpx.AsyncClient(
        timeout=httpx.Timeout(15.0),
        headers={
            "User-Agent": (
                "KnightBot/0.1 "
                "(Clarkson University information assistant)"
            )
        },
        follow_redirects=False,
    ) as client:
        for _ in range(MAX_REDIRECTS + 1):
            if not is_allowed_clarkson_url(current_url):
                raise ValueError(
                    "Redirect left the approved Clarkson domain"
                )

            response = await client.get(current_url)

            if response.is_redirect:
                location = response.headers.get("location")

                if not location:
                    raise httpx.HTTPError(
                        "Redirect did not include a destination"
                    )

                current_url = urljoin(current_url, location)
                continue

            response.raise_for_status()

            content_type = response.headers.get(
                "content-type",
                ""
            ).lower()

            if "text/html" not in content_type:
                raise ValueError(
                    "The Clarkson source is not an HTML page"
                )

            if len(response.content) > MAX_PAGE_BYTES:
                raise ValueError(
                    "The Clarkson page is too large to process"
                )

            title, text = extract_page_text(response.text)

            if not text:
                raise ValueError(
                    "No readable text was found on the Clarkson page"
                )

            return LivePage(
                url=str(response.url),
                title=title,
                text=text,
                fetched_at=datetime.now(
                    timezone.utc
                ).isoformat(),
            )

    raise httpx.TooManyRedirects(
        "Clarkson page redirected too many times"
    )