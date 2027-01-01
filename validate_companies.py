import json
import re
from job_matching import is_tech_title
import sys

from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import Request, urlopen


# Companies and their recruitment platforms
BOARDS = [
    ("Marshall Wace", "greenhouse", "mwinternshipprogram"),
    ("Virtu Financial", "greenhouse", "virtu"),
    ("Amperesand", "greenhouse", "amperesand"),
    ("BlockTech", "ashby", "blocktech"),
    ("Airwallex", "ashby", "airwallex"),
    ("Simular", "ashby", "simular"),
    ("CSIT", "lever", "csit"),
]


# Retrieve JSON data from an API
def get_json(url):
    request = Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": "TrynApply/1.0"
        }
    )

    with urlopen(request, timeout=15) as response:
        return json.load(response)


# Retrieve job postings from different platforms
def get_postings(source, token):

    # Lever API
    if source == "lever":
        jobs = []
        seen = set()

        for _ in range(100):
            url = (
                f"https://api.lever.co/v0/postings/{token}"
                f"?mode=json&skip={len(jobs)}&limit=100"
            )

            page = get_json(url)

            if not isinstance(page, list):
                raise ValueError("Expected a list of Lever postings")

            if not page:
                return jobs

            for job in page:
                if job["id"] in seen:
                    raise ValueError("Duplicate Lever ID, retry this board")

                seen.add(job["id"])
                jobs.append(job)

        raise ValueError("Pagination limit reached")

    # Greenhouse API
    if source == "greenhouse":
        url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"

    # Ashby API
    elif source == "ashby":
        url = f"https://api.ashbyhq.com/posting-api/job-board/{token}"

    else:
        raise ValueError("Unknown platform")

    data = get_json(url)
    jobs = data["jobs"]

    if not isinstance(jobs, list):
        raise ValueError("Expected a jobs list")

    # Only include publicly listed Ashby jobs
    if source == "ashby":
        return [
            job for job in jobs
            if job["isListed"] is True
        ]

    # Check Greenhouse response completeness
    total = (data.get("meta") or {}).get("total")

    if total is not None and total != len(jobs):
        raise ValueError("Greenhouse count mismatch, retry this board")

    return jobs


# Convert different API formats into a common structure
def normalise(source, job):

    if source == "greenhouse":
        title = job["title"]
        locations = [(job.get("location") or {}).get("name")]
        url = job["absolute_url"]
        employment = ""

    elif source == "ashby":
        title = job["title"]
        locations = [job.get("location")]

        locations.extend(
            item.get("location")
            for item in job.get("secondaryLocations") or []
        )

        url = job["jobUrl"]
        employment = job.get("employmentType") or ""

    else:
        categories = job.get("categories") or {}

        title = job["text"]
        locations = [categories.get("location")]

        locations.extend(
            categories.get("allLocations") or []
        )

        url = job["hostedUrl"]
        employment = categories.get("commitment") or ""

    if not title or not url:
        raise ValueError("Missing title or URL")

    return {
        "title": title,
        "location": " | ".join(
            place for place in locations if place
        ),
        "url": url,
        "employment": employment
    }


# Filter Singapore technology internships
def preview(source, token, keywords):

    jobs = get_postings(source, token)

    singapore_count = 0
    matches = []

    for raw in jobs:
        job = normalise(source, raw)

        # Check location
        if not re.search(
            r"\b(?:singapore|sg)\b",
            job["location"],
            re.I
        ):
            continue

        singapore_count += 1

        title = job["title"].lower()
        role = title + " " + job["employment"].lower()

        # Check internship status
        if not re.search(r"\b(?:intern|internship)\b", role):
            continue

        # Check technical keywords
        if is_tech_title(title, keywords):
            matches.append(job)

    return len(jobs), singapore_count, matches


# Main execution
def main():

    from fetch_jobs import TECH_KEYWORDS

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")

    checked = 0
    total_matches = 0

    for company, source, token in BOARDS:

        label = f"{company} [{source}/{token}]"

        try:
            total, local, matches = preview(
                source,
                token,
                TECH_KEYWORDS
            )

        except HTTPError as error:
            print(f"FAILED  {label} - HTTP {error.code}")
            continue

        except (
            OSError,
            HTTPException,
            ValueError,
            KeyError,
            TypeError,
            AttributeError
        ) as error:

            print(f"FAILED  {label} - {type(error).__name__}: {error}")
            continue

        checked += 1
        total_matches += len(matches)

        print(
            f"OK  {label} - listed={total} "
            f"SG={local} matches={len(matches)}"
        )

        for job in matches:
            print(f"    {job['title']}  {job['url']}")

    print(f"\nBoards checked successfully: {checked}/{len(BOARDS)}")
    print(f"Matching postings before cross-board deduplication: {total_matches}")


if __name__ == "__main__":
    main()