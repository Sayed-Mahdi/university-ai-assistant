import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

SOURCES = [
    "https://www.clarkson.edu/admissions-aid/graduate/how-to-apply",
    "https://gradapp.clarkson.edu/apply/",
    "https://www.clarkson.edu/admissions-aid/graduate/cost-aid",
    "https://www.clarkson.edu/admissions-financial-aid/sas/student-accounts/tuition-fees",
    "https://www.clarkson.edu/admissions-aid/graduate/cost-aid/graduate-student-financial-aid-guide",
    "https://www.clarkson.edu/admissions-aid/undergraduate/how-to-apply",
    "https://www.clarkson.edu/international-admissions-requirements",
    "https://www.clarkson.edu/student-life/housing-dining/residence-life",
    "https://www.clarkson.edu/academics/graduate/programs",
    "https://www.clarkson.edu/admissions-financial-aid/sas/course-descriptions-class-schedules",
]

OUTPUT_DIRECTORY = Path("data/raw/clarkson")

REMOVE_TAGS = [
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
]


def make_filename(url: str) -> str:
    path = urlparse(url).path.strip("/")

    if not path:
        return "home.md"

    slug = re.sub(r"[^a-z0-9]+", "-", path.lower())
    slug = slug.strip("-")

    return f"{slug}.md"


def clean_lines(text: str) -> str:
    lines = []

    for raw_line in text.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()

        if not line:
            continue

        if lines and line == lines[-1]:
            continue

        lines.append(line)

    return "\n\n".join(lines)


def extract_page(url: str, client: httpx.Client) -> str:
    response = client.get(url)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    for tag_name in REMOVE_TAGS:
        for tag in soup.find_all(tag_name):
            tag.decompose()

    content = (
        soup.find("main")
        or soup.find("article")
        or soup.body
    )

    if content is None:
        raise ValueError(f"No readable content found at {url}")

    heading = soup.find("h1")

    if heading:
        title = heading.get_text(" ", strip=True)
    elif soup.title:
        title = soup.title.get_text(" ", strip=True)
    else:
        title = url

    body = clean_lines(
        content.get_text("\n", strip=True)
    )

    retrieved_at = datetime.now(
        timezone.utc
    ).isoformat()

    return (
        f"# {title}\n\n"
        f"Source: {url}\n\n"
        f"Retrieved: {retrieved_at}\n\n"
        f"University: Clarkson University\n\n"
        f"{body}\n"
    )


def main() -> None:
    OUTPUT_DIRECTORY.mkdir(
        parents=True,
        exist_ok=True,
    )

    headers = {
        "User-Agent": (
            "ClarksonUniversityAssistant/0.1 "
            "(educational RAG project)"
        )
    }

    with httpx.Client(
        headers=headers,
        follow_redirects=True,
        timeout=30.0,
    ) as client:
        for index, url in enumerate(SOURCES, start=1):
            filename = make_filename(url)
            destination = OUTPUT_DIRECTORY / filename

            print(
                f"[{index}/{len(SOURCES)}] Fetching {url}"
            )

            try:
                document = extract_page(url, client)
                destination.write_text(
                    document,
                    encoding="utf-8",
                )
                print(f"Saved {destination}")
            except (
                httpx.HTTPError,
                OSError,
                ValueError,
            ) as error:
                print(f"Failed: {error}")

            time.sleep(0.5)


if __name__ == "__main__":
    main()