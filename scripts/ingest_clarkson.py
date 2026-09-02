import re
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup


SEED_URLS = [
    "https://www.clarkson.edu/academics",
    "https://www.clarkson.edu/academics/majors-minors",
    "https://www.clarkson.edu/academics/graduate/programs",
    "https://www.clarkson.edu/academics/majors-minors/data-science-grad",
    "https://www.clarkson.edu/admissions-aid/graduate/how-to-apply",
    "https://www.clarkson.edu/admissions-aid/graduate/cost-aid",
    "https://www.clarkson.edu/admissions-aid/graduate/cost-aid/graduate-student-financial-aid-guide",
    "https://www.clarkson.edu/admissions-aid/undergraduate/how-to-apply",
    "https://www.clarkson.edu/international-admissions-requirements",
    "https://www.clarkson.edu/admissions-financial-aid/sas",
    "https://www.clarkson.edu/admissions-financial-aid/sas/student-accounts/tuition-fees",
    "https://www.clarkson.edu/admissions-financial-aid/sas/course-descriptions-class-schedules",
    "https://www.clarkson.edu/student-life",
    "https://www.clarkson.edu/student-life/housing-dining/residence-life",
    "https://www.clarkson.edu/about",
    "https://gradapp.clarkson.edu/apply/",
    "https://directories.clarkson.edu/online-course-catalog/course-schedule.php",
]

OUTPUT_DIRECTORY = Path("data/raw/clarkson")

MAX_PAGES = 250
MAX_DEPTH = 3
REQUEST_DELAY_SECONDS = 0.4
MAX_PAGE_BYTES = 2_000_000
USER_AGENT = "KnightBotCrawler/0.1"

ALLOWED_HOSTS = {
    "clarkson.edu",
    "www.clarkson.edu",
    "gradapp.clarkson.edu",
    "directories.clarkson.edu",
}

CRAWL_HOSTS = {
    "clarkson.edu",
    "www.clarkson.edu",
}

ALLOWED_PATH_PREFIXES = (
    "/academics",
    "/admissions-aid",
    "/admissions-financial-aid",
    "/international-admissions",
    "/student-life",
    "/about",
    "/majors-minors",
)

SKIP_PATH_PARTS = (
    "/news-events",
    "/give",
    "/alumni",
    "/athletics",
    "/events",
    "/event/",
    "/faculty/",
    "/staff/",
    "/directory/",
    "/search",
    "/privacy",
    "/accessibility",
    "/brand",
)

SKIP_EXTENSIONS = (
    ".jpg",
    ".jpeg",
    ".png",
    ".gif",
    ".svg",
    ".webp",
    ".mp4",
    ".mp3",
    ".zip",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".ppt",
    ".pptx",
)

REMOVE_TAGS = (
    "script",
    "style",
    "noscript",
    "svg",
    "form",
    "button",
    "nav",
    "footer",
    "header",
    "aside",
)


def canonicalize_url(url: str) -> str | None:
    parsed = urlparse(url)

    hostname = (parsed.hostname or "").lower()

    if parsed.scheme not in {"http", "https"}:
        return None

    if hostname not in ALLOWED_HOSTS:
        return None

    path = re.sub(r"/{2,}", "/", parsed.path or "/")

    if path.lower().endswith(SKIP_EXTENSIONS):
        return None

    normalized_path = path.rstrip("/") or "/"

    return urlunparse(
        (
            "https",
            hostname,
            normalized_path,
            "",
            "",
            "",
        )
    )


def should_fetch_url(url: str) -> bool:
    parsed = urlparse(url)
    hostname = (parsed.hostname or "").lower()
    path = parsed.path.lower()

    if hostname not in ALLOWED_HOSTS:
        return False

    if any(part in path for part in SKIP_PATH_PARTS):
        return False

    if hostname not in CRAWL_HOSTS:
        return url in {
            canonicalize_url(seed_url)
            for seed_url in SEED_URLS
        }

    return path == "/" or path.startswith(
        ALLOWED_PATH_PREFIXES
    )


def should_follow_links(url: str) -> bool:
    hostname = (urlparse(url).hostname or "").lower()

    return hostname in CRAWL_HOSTS


def make_filename(url: str) -> str:
    parsed = urlparse(url)

    path = parsed.path.strip("/")

    if not path:
        path = "home"

    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        path.lower(),
    ).strip("-")

    if parsed.hostname not in {
        "clarkson.edu",
        "www.clarkson.edu",
    }:
        hostname_slug = re.sub(
            r"[^a-z0-9]+",
            "-",
            (parsed.hostname or "source").lower(),
        ).strip("-")

        slug = f"{hostname_slug}-{slug}"

    return f"{slug}.md"


def clean_lines(text: str) -> str:
    lines: list[str] = []
    previous_line = ""

    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()

        if not line:
            continue

        if line == previous_line:
            continue

        lines.append(line)
        previous_line = line

    return "\n".join(lines)


def load_robots(
    client: httpx.Client,
) -> RobotFileParser | None:
    robots_url = "https://www.clarkson.edu/robots.txt"

    try:
        response = client.get(robots_url)
        response.raise_for_status()

        parser = RobotFileParser()
        parser.set_url(robots_url)
        parser.parse(response.text.splitlines())

        return parser
    except httpx.HTTPError:
        return None


def extract_page(
    url: str,
    client: httpx.Client,
) -> tuple[str, list[str]]:
    response = client.get(url)
    response.raise_for_status()

    content_type = response.headers.get(
        "content-type",
        "",
    ).lower()

    if "text/html" not in content_type:
        raise ValueError("Page is not HTML")

    if len(response.content) > MAX_PAGE_BYTES:
        raise ValueError("Page is too large")

    soup = BeautifulSoup(
        response.text,
        "html.parser",
    )

    discovered_links: list[str] = []

    if should_follow_links(url):
        for link in soup.find_all("a", href=True):
            absolute_url = urljoin(
                str(response.url),
                link["href"],
            )

            canonical_url = canonicalize_url(
                absolute_url
            )

            if (
                canonical_url
                and should_fetch_url(canonical_url)
            ):
                discovered_links.append(canonical_url)

    heading = soup.find("h1")

    if heading:
        title = heading.get_text(" ", strip=True)
    elif soup.title:
        title = soup.title.get_text(" ", strip=True)
    else:
        title = url

    for tag_name in REMOVE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    content_candidates = [
        *soup.find_all("main"),
        *soup.find_all("article"),
    ]

    if soup.body is not None:
        content_candidates.append(soup.body)

    content = max(
        content_candidates,
        key=lambda candidate: len(
            candidate.get_text(" ", strip=True)
        ),
        default=None,
    )

    if content is None:
        raise ValueError("No readable content found")

    body = clean_lines(
        content.get_text("\n", strip=True)
    )

    if len(body) < 100:
        raise ValueError("Page does not contain enough text")

    retrieved_at = datetime.now(
        timezone.utc
    ).isoformat()

    document = (
        f"# {title}\n\n"
        f"Source: {response.url}\n\n"
        f"Retrieved: {retrieved_at}\n\n"
        f"University: Clarkson University\n\n"
        f"{body}\n"
    )

    return document, discovered_links


def main() -> None:
    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    queue: deque[tuple[str, int]] = deque()

    for seed_url in SEED_URLS:
        canonical_url = canonicalize_url(seed_url)

        if canonical_url:
            queue.append((canonical_url, 0))

    visited: set[str] = set()
    saved_count = 0
    failed_count = 0

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "text/html,application/xhtml+xml",
    }

    with httpx.Client(
        headers=headers,
        follow_redirects=True,
        timeout=30.0,
    ) as client:
        robots_parser = load_robots(client)

        while queue and saved_count < MAX_PAGES:
            url, depth = queue.popleft()

            if url in visited:
                continue

            visited.add(url)

            if not should_fetch_url(url):
                continue

            hostname = (
                urlparse(url).hostname or ""
            ).lower()

            if (
                robots_parser is not None
                and hostname in CRAWL_HOSTS
                and not robots_parser.can_fetch(
                    USER_AGENT,
                    url,
                )
            ):
                print(f"Robots policy skipped: {url}")
                continue

            print(
                f"[{saved_count + 1}/{MAX_PAGES}] "
                f"Depth {depth}: {url}"
            )

            try:
                document, discovered_links = (
                    extract_page(url, client)
                )

                destination = (
                    OUTPUT_DIRECTORY
                    / make_filename(url)
                )

                destination.write_text(
                    document,
                    encoding="utf-8",
                )

                saved_count += 1

                print(f"Saved {destination}")

                if depth < MAX_DEPTH:
                    for discovered_url in discovered_links:
                        if discovered_url not in visited:
                            queue.append(
                                (
                                    discovered_url,
                                    depth + 1,
                                )
                            )
            except (
                httpx.HTTPError,
                OSError,
                ValueError,
            ) as error:
                failed_count += 1
                print(f"Failed: {url}: {error}")

            time.sleep(REQUEST_DELAY_SECONDS)

    print()
    print("Clarkson crawl complete")
    print(f"Pages saved: {saved_count}")
    print(f"Pages failed: {failed_count}")
    print(f"URLs inspected: {len(visited)}")
    print(f"Output: {OUTPUT_DIRECTORY.resolve()}")


if __name__ == "__main__":
    main()