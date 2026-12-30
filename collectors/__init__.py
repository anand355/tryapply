import requests

from . import greenhouse
from . import ashby
from . import lever


# Map recruitment platforms to collector functions
COLLECTORS = {
    "greenhouse": greenhouse.fetch,
    "ashby": ashby.fetch,
    "lever": lever.fetch
}


# Shared HTTP request function
def get_json(url, **params):

    response = requests.get(
        url,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    return response.json()


# Retrieve jobs using the appropriate collector
def fetch_jobs(platform, token):

    # Check whether the platform is supported
    if platform not in COLLECTORS:
        raise ValueError(
            f"Unknown platform: {platform}"
        )

    jobs = []
    seen = set()

    # Select the appropriate collector
    collector = COLLECTORS[platform]

    for job in collector(token, get_json):

        # Validate external job ID
        if job["id"] is None or not str(job["id"]).strip():
            raise ValueError("Missing job ID")

        # Convert all IDs to strings
        job["id"] = str(job["id"]).strip()

        # Prevent duplicate job IDs
        if job["id"] in seen:
            raise ValueError(
                f"Repeated job ID: {job['id']}"
            )

        seen.add(job["id"])

        jobs.append(job)

    return jobs