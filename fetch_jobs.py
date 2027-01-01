import html
import re

from time import perf_counter, sleep
from job_matching import is_tech_title

import requests
from bs4 import BeautifulSoup

from analytics import analyse_jobs
from collectors import fetch_jobs
from skills import extract_skills

from database import (
    get_companies,
    get_connection,
    get_active_job_ids,
    update_missing_jobs,
    insert_job,
    sync_job_skills,
    start_pipeline_run,
    finish_pipeline_run,
    fail_pipeline_run
)


# --------------------------------------------------
# TECHNOLOGY KEYWORDS
# --------------------------------------------------

TECH_KEYWORDS = [
    "software",
    "technology",
    "developer",
    "backend",
    "frontend",
    "full stack",
    "machine learning",
    "artificial intelligence",
    "data science",
    "data analyst",
    "data engineering",
    "embedded",
    "firmware",
    "hardware",
    "cybersecurity",
    "cloud",
    "devops",
    "robotics",
    "mobile engineering"
]


# --------------------------------------------------
# DESCRIPTION CLEANING
# --------------------------------------------------

def clean_description(raw_description):

    decoded = html.unescape(raw_description or "")

    soup = BeautifulSoup(decoded, "html.parser")

    text = soup.get_text(
        separator=" ",
        strip=True
    )

    return " ".join(text.split())


# --------------------------------------------------
# JOB FILTERING
# --------------------------------------------------

def is_match(job):

    title = job["title"].lower()

    location = job["location"]["name"]

    employment = (job.get("employment") or "").lower()

    role = title + " " + employment

    # Check Singapore location
    if not re.search(
        r"\b(singapore|sg)\b",
        location,
        re.IGNORECASE
    ):
        return False

    # Check internship status
    if not re.search(
        r"\b(intern|internship)\b",
        role
    ):
        return False

    return is_tech_title(title, TECH_KEYWORDS)


# --------------------------------------------------
# MULTI-PLATFORM JOB COLLECTION
# --------------------------------------------------

def fetch_with_retry(platform, board_token):

    for attempt in range(3):

        try:
            return fetch_jobs(platform, board_token)

        except (requests.Timeout, requests.HTTPError) as error:

            if isinstance(error, requests.HTTPError):
                if getattr(error.response, "status_code", None) not in (502, 503, 504):
                    raise

            if attempt == 2:
                raise

            delay = 2 ** attempt

            print(
                f"{platform}/{board_token}: "
                f"retry {attempt+1}/2 in {delay}s"
            )

            sleep(delay)


def collect_jobs(companies):

    matches = []
    failed_companies = []

    jobs_fetched = 0
    jobs_expired = 0

    for company_id, company_name, board_token, platform in companies:

        label = f"{company_name} [{platform}]"

        try:

            company_jobs = fetch_with_retry(
                platform,
                board_token
            )

            # Protect against empty API responses
            if not company_jobs:
                raise ValueError(
                    "Empty response, skipping expiry check"
                )

            # Retrieve all available job IDs
            current_ids = {
                job["id"]
                for job in company_jobs
            }

            # Filter matching internships
            matching_jobs = [
                job
                for job in company_jobs
                if is_match(job)
            ]

        except (
            requests.exceptions.RequestException,
            ValueError,
            KeyError,
            TypeError,
            AttributeError,
            IndexError
        ) as error:

            print(f"{label} failed: {error}")

            failed_companies.append(label)

            continue

        # Compare existing and current job IDs
        database_ids = get_active_job_ids(company_id)

        missing_ids = database_ids - current_ids

        jobs_expired += update_missing_jobs(
            company_id,
            missing_ids
        )

        # Attach company information
        for job in matching_jobs:

            job["company_id"] = company_id
            job["company_name"] = company_name

        matches.extend(matching_jobs)

        jobs_fetched += len(company_jobs)

        print(
            f"{label}: "
            f"{len(company_jobs)} fetched, "
            f"{len(matching_jobs)} matched, "
            f"{len(missing_ids)} missing"
        )

    return (
        matches,
        failed_companies,
        jobs_fetched,
        jobs_expired
    )


# --------------------------------------------------
# JOB PROCESSING AND SKILL SYNCHRONISATION
# --------------------------------------------------

def process_jobs(matches):

    job_records = []

    all_skills = set()

    skills_by_job = {}

    jobs_new = 0

    with get_connection() as conn:

        for job in matches:

            # Insert or update job
            job_id, is_new = insert_job(conn, job)

            if is_new:
                jobs_new += 1

            # Clean job description
            description = clean_description(
                job["content"]
            )

            # Extract and deduplicate skills
            skills = sorted(
                set(extract_skills(description))
            )

            all_skills.update(skills)

            # Preserve existing skills when the
            # API provides an empty description
            if description:
                skills_by_job[job_id] = skills

            # Prepare analytics data
            job_records.append({
                "company": job["company_name"],
                "role": job["title"],
                "location": job["location"]["name"],
                "skills": "|".join(skills),
                "link": job["absolute_url"]
            })

            # Display job information
            print(f"\nJob ID: {job_id}")
            print(f"Company: {job['company_name']}")
            print(f"Position: {job['title']}")
            print(f"Location: {job['location']['name']}")
            print(f"Link: {job['absolute_url']}")

            print(
                f"Skills: "
                f"{', '.join(skills) or 'None detected'}"
            )

            print("-" * 50)

        # Synchronise database relationships
        added, removed = sync_job_skills(
            conn,
            skills_by_job
        )

    total_relationships = sum(
        len(skills)
        for skills in skills_by_job.values()
    )

    print(
        f"\nTotal job-skill relationships extracted: "
        f"{total_relationships}"
    )

    print(
        f"Total unique skills extracted: "
        f"{len(all_skills)}"
    )

    print(f"New skill relationships: {added}")

    print(f"Removed skill relationships: {removed}")

    return job_records, jobs_new


# --------------------------------------------------
# SKILL ANALYTICS
# --------------------------------------------------

def display_statistics(job_records):

    table, total_jobs, valid_jobs = analyse_jobs(
        job_records
    )

    print("\n--- SKILL ANALYSIS ---")

    print(f"Total jobs: {total_jobs}")

    print(f"Jobs with skills: {valid_jobs}")

    print(
        f"Jobs without skills: "
        f"{total_jobs - valid_jobs}"
    )

    if valid_jobs:

        sorted_skills = sorted(
            table.items(),
            key=lambda item: (-item[1], item[0])
        )

        for skill, count in sorted_skills:

            percentage = count / valid_jobs * 100

            print(
                f"{skill}: {count} "
                f"({percentage:.2f}%)"
            )


# --------------------------------------------------
# PIPELINE EXECUTION
# --------------------------------------------------

def run_pipeline(run_id):

    companies = get_companies()

    print(f"Companies loaded: {len(companies)}\n")

    (
        matches,
        failed_companies,
        jobs_fetched,
        jobs_expired
    ) = collect_jobs(companies)

    jobs_new = 0

    # Handle complete collection failure
    if len(failed_companies) == len(companies):

        status = "FAILED"

        error_message = (
            ", ".join(failed_companies)
            or "No companies configured."
        )

    else:

        start_time = perf_counter()

        job_records, jobs_new = process_jobs(matches)

        processing_time = perf_counter() - start_time

        print(
            f"\nProcessing time: "
            f"{processing_time:.4f} seconds"
        )

        display_statistics(job_records)

        status = (
            "PARTIAL"
            if failed_companies
            else "SUCCESS"
        )

        error_message = (
            ", ".join(failed_companies)
            or None
        )

    # Save pipeline results
    finish_pipeline_run(
        run_id=run_id,
        companies_attempted=len(companies),
        companies_failed=len(failed_companies),
        jobs_fetched=jobs_fetched,
        jobs_matched=len(matches),
        jobs_new=jobs_new,
        jobs_expired=jobs_expired,
        status=status,
        error_message=error_message
    )

    # Display final summary
    print("\n--- PIPELINE SUMMARY ---")

    print(f"Run ID: {run_id}")
    print(f"Status: {status}")
    print(f"Companies checked: {len(companies)}")
    print(f"Failed companies: {failed_companies}")
    print(f"Jobs fetched: {jobs_fetched}")
    print(f"Jobs matched: {len(matches)}")
    print(f"New jobs: {jobs_new}")
    print(f"Expired jobs: {jobs_expired}")

    if status == "FAILED":

        raise SystemExit(
            "No company collections succeeded."
        )


# --------------------------------------------------
# MAIN ENTRY POINT
# --------------------------------------------------

def main():

    run_id = start_pipeline_run()

    print(f"Pipeline run {run_id} started")

    try:

        run_pipeline(run_id)

    except Exception as error:

        print("\n--- PIPELINE FAILED ---")

        print(f"Run ID: {run_id}")

        print(f"Error: {type(error).__name__}")

        try:

            fail_pipeline_run(
                run_id,
                type(error).__name__
            )

        except Exception as logging_error:

            print(
                f"Could not log failure: "
                f"{logging_error}"
            )

        raise


if __name__ == "__main__":
    main()