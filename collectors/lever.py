def fetch(token, get_json):

    url = f"https://api.lever.co/v0/postings/{token}"

    offset = 0

    # Maximum of 100 pages as a safety limit
    for _ in range(100):

        page = get_json(
            url,
            mode="json",
            skip=offset,
            limit=100
        )

        # Check response format
        if not isinstance(page, list):
            raise ValueError("Invalid Lever response")

        # Stop when there are no remaining jobs
        if not page:
            return

        for job in page:

            categories = job.get("categories") or {}

            # Retrieve job locations
            places = [
                categories.get("location")
            ]

            places.extend(
                categories.get("allLocations") or []
            )

            # Retrieve main description
            sections = [
                job.get("description")
                or job.get("descriptionPlain")
            ]

            # Retrieve requirements and responsibilities
            for section in job.get("lists") or []:

                sections.append(
                    section.get("content")
                )

            # Retrieve additional information
            sections.append(
                job.get("additional")
            )

            # Normalise job structure
            yield {
                "id": job["id"],

                "title": job["text"],

                "location": {
                    "name": " | ".join(
                        dict.fromkeys(
                            p for p in places if p
                        )
                    )
                },

                "absolute_url": job["hostedUrl"],

                "content": " ".join(
                    s for s in sections if s
                ),

                "employment": (
                    categories.get("commitment") or ""
                )
            }

        offset += len(page)

    raise ValueError("Lever pagination limit reached")