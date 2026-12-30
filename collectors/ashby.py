from urllib.parse import urlsplit


def fetch(token, get_json):

    url = (
        f"https://api.ashbyhq.com/"
        f"posting-api/job-board/{token}"
    )

    data = get_json(url)

    for job in data["jobs"]:

        # Skip unlisted positions
        if job["isListed"] is not True:
            continue

        link = job["jobUrl"]

        # Extract job ID from URL
        job_id = urlsplit(link).path.rstrip("/").split("/")[-1]

        # Collect primary location
        places = [job.get("location")]

        # Collect secondary locations
        for item in job.get("secondaryLocations") or []:
            places.append(item.get("location"))

        # Normalise job structure
        yield {
            "id": job_id,

            "title": job["title"],

            "location": {
                "name": " | ".join(
                    p for p in places if p
                )
            },

            "absolute_url": link,

            "content": (
                job.get("descriptionHtml")
                or job.get("descriptionPlain")
                or ""
            ),

            "employment": job.get("employmentType") or ""
        }