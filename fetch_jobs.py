import requests
import re
import html

from bs4 import BeautifulSoup
from time import perf_counter

from skills import extract_skills
from analytics import analyse_jobs

from database import (
    get_connection,
    get_companies,
    insert_job,
    insert_skills,
    get_skill_ids,
    insert_job_skills,
    get_active_job_ids,
    update_missing_jobs,
    start_pipeline_run,
    finish_pipeline_run,
    fail_pipeline_run
)


TECH_KEYWORDS = [
    "software", "technology", "developer",
    "backend", "frontend", "full stack",
    "machine learning", "artificial intelligence",
    "data science", "data analyst", "data engineering",
    "embedded", "firmware", "hardware",
    "cybersecurity", "cloud", "devops",
    "robotics", "mobile engineering"
]


# Clean HTML from job descriptions
def clean_description(raw_description):
    decoded = html.unescape(raw_description)

    soup = BeautifulSoup(decoded, "html.parser")

    text = soup.get_text(separator=" ", strip=True)

    return " ".join(text.split())


# Retrieve jobs from Greenhouse API
def fetch_jobs(company):
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"

    params = {"content": "true"}

    response = requests.get(
        url,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    return data["jobs"]


# Collect jobs and identify missing listings
def collect_jobs(companies):
    jobs = []
    failed_companies = []
    jobs_expired = 0

    for company_id, company_name, board_token in companies:
        try:
            company_jobs = fetch_jobs(board_token)

            if not company_jobs:
                print(f"{company_name}: Empty response, skipping expiry check")
                failed_companies.append(board_token)
                continue

            current_ids = {
                job["id"] for job in company_jobs
            }

            database_ids = get_active_job_ids(company_id)

            missing_ids = database_ids - current_ids

            jobs_expired += update_missing_jobs(
                company_id,
                missing_ids
            )

            print(f"{company_name}: {len(company_jobs)} jobs retrieved")
            print(f"Potentially expired jobs: {len(missing_ids)}")

            if missing_ids:
                print(f"Missing job IDs: {missing_ids}")

            for job in company_jobs:
                job["company_id"] = company_id
                job["company_name"] = company_name

            jobs.extend(company_jobs)

        except requests.exceptions.RequestException as error:
            print(f"Failed to fetch {company_name}: {error}")
            failed_companies.append(board_token)

    print(f"\nTotal jobs retrieved: {len(jobs)}")
    print(f"Failed companies: {failed_companies}")

    return jobs, failed_companies, jobs_expired


# Filter jobs, extract skills and save to PostgreSQL
def process_jobs(jobs):
    job_records = []
    all_skills = set()
    job_skill_names = []

    jobs_new = 0

    start_time = perf_counter()

    with get_connection() as conn:

        for job in jobs:
            title = job["title"]
            location = job["location"]["name"]

            # Filter internships
            if not re.search(
                r"\b(intern|internship)\b",
                title,
                re.IGNORECASE
            ):
                continue

            # Filter Singapore jobs
            if "singapore" not in location.lower():
                continue

            # Filter technical positions
            if not any(
                keyword in title.lower()
                for keyword in TECH_KEYWORDS
            ):
                continue

            # Insert or update job
            job_id, is_new = insert_job(conn, job)

            if is_new:
                jobs_new += 1

            print(f"Job ID: {job_id}")

            # Extract skills
            description = clean_description(job["content"])
            skills = extract_skills(description)

            all_skills.update(skills)

            # Collect job-skill relationships
            for skill in skills:
                job_skill_names.append((job_id, skill))

            # Store records for analytics
            job_records.append({
                "company": job["company_name"],
                "role": title,
                "location": location,
                "skills": "|".join(sorted(skills)),
                "link": job["absolute_url"]
            })

            print(f"Company: {job['company_name']}")
            print(f"Position: {job['title']}")
            print(f"Link: {job['absolute_url']}")
            print("-" * 30)
            print(f"Skills: {', '.join(sorted(skills))}")

        # Insert unique skills
        insert_skills(conn, sorted(all_skills))

        # Retrieve skill IDs
        skill_ids = get_skill_ids(conn)

        job_skills = []

        for job_id, skill_name in job_skill_names:
            skill_id = skill_ids[skill_name]
            job_skills.append((job_id, skill_id))

        # Insert relationships
        insert_job_skills(conn, job_skills)

    end_time = perf_counter()

    print(f"\nProcessing time: {end_time - start_time:.4f} seconds")
    print(f"Total job-skill relationships: {len(job_skills)}")
    print(f"Total unique skills extracted: {len(all_skills)}")

    return job_records, jobs_new


# Display skill analytics
def display_statistics(job_records):
    table, total_jobs, valid_jobs = analyse_jobs(job_records)

    print("\n--- SKILL ANALYSIS ---")
    print(f"Total jobs: {total_jobs}")
    print(f"Jobs with skills: {valid_jobs}")
    print(f"Jobs without skills: {total_jobs - valid_jobs}")

    result = sorted(
        table.items(),
        key=lambda x: x[1],
        reverse=True
    )

    for skill, count in result:
        percentage = (count / valid_jobs) * 100 if valid_jobs else 0

        print(f"{skill}: {count} ({percentage:.2f}%)")


# Coordinate the entire pipeline
def run_pipeline(run_id):
    companies = get_companies()

    jobs, failed_companies, jobs_expired = collect_jobs(companies)

    # Handle complete collection failure
    if len(failed_companies) == len(companies):
        finish_pipeline_run(
            run_id=run_id,
            companies_attempted=len(companies),
            companies_failed=len(failed_companies),
            jobs_fetched=len(jobs),
            jobs_matched=0,
            jobs_new=0,
            jobs_expired=jobs_expired,
            status="FAILED",
            error_message="No company collections succeeded."
        )

        raise SystemExit("No company collections succeeded.")

    # Process and save jobs
    job_records, jobs_new = process_jobs(jobs)

    # Display analytics
    display_statistics(job_records)

    # Determine pipeline status
    status = "PARTIAL" if failed_companies else "SUCCESS"

    error_message = (
        ", ".join(failed_companies)
        if failed_companies else None
    )

    # Record pipeline results
    finish_pipeline_run(
        run_id=run_id,
        companies_attempted=len(companies),
        companies_failed=len(failed_companies),
        jobs_fetched=len(jobs),
        jobs_matched=len(job_records),
        jobs_new=jobs_new,
        jobs_expired=jobs_expired,
        status=status,
        error_message=error_message
    )

    print("\n--- PIPELINE SUMMARY ---")
    print(f"Run ID: {run_id}")
    print(f"Status: {status}")
    print(f"New jobs: {jobs_new}")
    print(f"Expired jobs: {jobs_expired}")


# Entry point and unexpected error handling
def main():
    run_id = start_pipeline_run()

    print(f"Pipeline run {run_id} started")

    try:
        run_pipeline(run_id)

    except Exception as error:
        error_message = type(error).__name__

        print("\n--- PIPELINE FAILED ---")
        print(f"Run ID: {run_id}")
        print(f"Error: {error_message}")

        try:
            fail_pipeline_run(run_id, error_message)

        except Exception as logging_error:
            print(f"Failed to record error: {logging_error}")

        raise


if __name__ == "__main__":
    main()