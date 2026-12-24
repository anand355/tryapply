import requests
import re
import html
from bs4 import BeautifulSoup
from skills import extract_skills
from analytics import analyse_jobs
TECH_KEYWORDS = [
    "software", "technology", "developer",
    "backend", "frontend", "full stack",
    "machine learning", "artificial intelligence",
    "data science", "data analyst", "data engineering",
    "embedded", "firmware", "hardware",
    "cybersecurity", "cloud", "devops",
    "robotics", "mobile engineering"
]
def clean_description(raw_description):
    decoded = html.unescape(raw_description)

    soup = BeautifulSoup(decoded, "html.parser")

    text = soup.get_text(separator=" ", strip=True)

    return " ".join(text.split())

def fetch_jobs(company):
    url = f"https://boards-api.greenhouse.io/v1/boards/{company}/jobs"

    params = {"content": "true"}

    response = requests.get(url, params=params, timeout=15)
    response.raise_for_status()

    data = response.json()

    return data["jobs"]

companies = ["trustbank",  "agoda", "schonfeld"]
jobs = []
failed_companies = []

for company in companies:
    try:
        company_jobs = fetch_jobs(company)
        jobs.extend(company_jobs)

        print(f"{company}: {len(company_jobs)} jobs retrieved")

    except requests.exceptions.RequestException as error:
        print(f"Failed to fetch {company}: {error}")
        failed_companies.append(company)

print(f"\nTotal jobs retrieved: {len(jobs)}")
print(f"Failed companies: {failed_companies}")

if len(failed_companies) == len(companies):
    raise SystemExit("All company requests failed.")
job_records = []
for job in jobs:
    title = job["title"]
    location = job["location"]["name"]

    if not re.search(r"\b(intern|internship)\b", title, re.IGNORECASE):
        continue

    if "singapore" not in location.lower():
        continue
    if not any(keyword in title.lower() for keyword in TECH_KEYWORDS):
        continue
    description = clean_description(job["content"])
    skills = extract_skills(description)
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
table, total_jobs, valid_jobs = analyse_jobs(job_records)

print("\n--- SKILL ANALYSIS ---")
print(f"Total jobs: {total_jobs}")
print(f"Jobs with skills: {valid_jobs}")
print(f"Jobs without skills: {total_jobs - valid_jobs}")

result = sorted(table.items(), key=lambda x: x[1], reverse=True)

for skill, count in result:
    percentage = (count / valid_jobs) * 100
    print(f"{skill}: {count} ({percentage:.2f}%)")