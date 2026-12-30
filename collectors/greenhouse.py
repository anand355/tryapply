def fetch(token, get_json):

    url = (
        f"https://boards-api.greenhouse.io/v1/"
        f"boards/{token}/jobs"
    )

    data = get_json(url, content="true")

    jobs = data["jobs"]

    # Verify response completeness
    total = (data.get("meta") or {}).get("total")

    if total is not None and total != len(jobs):
        raise ValueError("Incomplete Greenhouse response")

    # Normalise each job
    for job in jobs:

        yield {
            "id": job["id"],

            "title": job["title"],

            "location": {
                "name": (
                    job.get("location") or {}
                ).get("name") or ""
            },

            "absolute_url": job["absolute_url"],

            "content": job.get("content") or "",

            "employment": ""
        }