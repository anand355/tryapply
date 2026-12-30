from unittest.mock import patch, call

import collectors
import fetch_jobs as pipeline


def test_greenhouse_id_is_text():
    job = {
        "id": 123,
        "title": "Firmware Intern",
        "absolute_url": "https://example.com/123",
        "location": {"name": "Singapore"},
        "content": "C++"
    }

    with patch.object(
        collectors,
        "get_json",
        return_value={"jobs": [job]}
    ):
        jobs = collectors.fetch_jobs(
            "greenhouse",
            "demo"
        )

    assert jobs[0]["id"] == "123"


def test_ashby_secondary_location():
    job = {
        "isListed": True,
        "title": "Software Engineer",
        "jobUrl": "https://jobs.ashbyhq.com/demo/abc-123?ref=test",
        "location": "Palo Alto",
        "secondaryLocations": [
            {"location": "Singapore"}
        ],
        "employmentType": "Intern",
        "descriptionPlain": "Python"
    }

    data = {
        "jobs": [
            job,
            dict(job, isListed=False)
        ]
    }

    with patch.object(
        collectors,
        "get_json",
        return_value=data
    ):
        jobs = collectors.fetch_jobs(
            "ashby",
            "demo"
        )

    assert len(jobs) == 1
    assert jobs[0]["id"] == "abc-123"
    assert pipeline.is_match(jobs[0])


def test_lever_pagination():
    rows = [
        {
            "id": str(i),
            "text": "Cloud Intern",
            "hostedUrl": f"https://example.com/{i}",
            "categories": {
                "location": "Singapore"
            },
            "description": "AWS"
        }
        for i in range(106)
    ]

    pages = [
        rows[:100],
        rows[100:],
        []
    ]

    with patch.object(
        collectors,
        "get_json",
        side_effect=pages
    ) as api:

        jobs = collectors.fetch_jobs(
            "lever",
            "csit"
        )

    assert len(jobs) == 106
    assert jobs[-1]["id"] == "105"

    offsets = [
        request.kwargs["skip"]
        for request in api.call_args_list[:2]
    ]

    assert offsets == [0, 100]


def test_all_platforms_reach_pipeline():
    companies = [
        (1, "Trust Bank", "trustbank", "greenhouse"),
        (2, "BlockTech", "blocktech", "ashby"),
        (3, "CSIT", "csit", "lever")
    ]

    def fake_fetch(platform, token):
        return [
            {
                "id": token,
                "title": "Software Engineer Intern",
                "location": {"name": "Singapore"},
                "employment": "",
                "content": "Python",
                "absolute_url": f"https://example.com/{token}"
            }
        ]

    with (
        patch.object(
            pipeline,
            "fetch_jobs",
            side_effect=fake_fetch
        ) as fetch,

        patch.object(
            pipeline,
            "get_active_job_ids",
            return_value=set()
        ),

        patch.object(
            pipeline,
            "update_missing_jobs",
            return_value=0
        )
    ):

        matches, failed, fetched, expired = (
            pipeline.collect_jobs(companies)
        )

    assert fetch.call_args_list == [
        call("greenhouse", "trustbank"),
        call("ashby", "blocktech"),
        call("lever", "csit")
    ]

    assert {
        job["company_id"] for job in matches
    } == {1, 2, 3}

    assert failed == []
    assert fetched == 3
    assert expired == 0


def test_empty_board_skips_expiry():
    companies = [
        (1, "CSIT", "csit", "lever")
    ]

    with (
        patch.object(
            pipeline,
            "fetch_jobs",
            return_value=[]
        ),

        patch.object(
            pipeline,
            "get_active_job_ids",
            return_value={"123"}
        ),

        patch.object(
            pipeline,
            "update_missing_jobs"
        ) as update
    ):

        matches, failed, fetched, expired = (
            pipeline.collect_jobs(companies)
        )

    update.assert_not_called()

    assert len(failed) == 1
    assert matches == []
    assert fetched == 0
    assert expired == 0