from unittest.mock import patch

import pytest
from requests.exceptions import Timeout

import collectors
import fetch_jobs as pipeline


JOB = {
    "id": 123,
    "title": "Software Engineer Intern",
    "location": {"name": "Singapore"},
    "absolute_url": "https://example.com/123",
    "content": "Python"
}


@pytest.mark.parametrize(
    "platform, response",
    [
        (
            "ashby",
            Timeout("Board timed out")
        ),
        (
            "greenhouse",
            {
                "jobs": [JOB],
                "meta": {"total": 2}
            }
        ),
        (
            "greenhouse",
            {
                "jobs": [
                    JOB,
                    dict(JOB, id="123")
                ]
            }
        ),
        (
            "lever",
            {"error": "Unexpected response"}
        )
    ],
    ids=[
        "api_timeout",
        "incomplete_response",
        "duplicate_job_ids",
        "invalid_response"
    ]
)
def test_bad_board_does_not_affect_other_companies(
    platform,
    response
):
    companies = [
        (1, "First", "first", platform),
        (2, "Second", "second", "greenhouse")
    ]

    def fake_get_json(url, **kwargs):

        if "/second/" in url:
            return {"jobs": [JOB]}

        assert "/first" in url, url

        if isinstance(response, Timeout):
            raise response

        return response

    with (
        patch.object(pipeline, "sleep"),
        patch.object(collectors, "get_json", side_effect=fake_get_json),

        patch.object(
            pipeline,
            "get_active_job_ids",
            return_value={"123"}
        ) as active,

        patch.object(
            pipeline,
            "update_missing_jobs",
            return_value=0
        ) as update
    ):

        matches, failed, fetched, expired = (
            pipeline.collect_jobs(companies)
        )

    active.assert_called_once_with(2)

    update.assert_called_once_with(2, set())

    assert len(matches) == 1
    assert matches[0]["company_id"] == 2
    assert len(failed) == 1
    assert fetched == 1
    assert expired == 0


def test_filtered_job_is_still_on_board():

    companies = [
        (1, "First", "first", "greenhouse")
    ]

    data = {
        "jobs": [
            dict(JOB, title="Finance Manager")
        ]
    }

    with (
        patch.object(
            collectors,
            "get_json",
            return_value=data
        ),

        patch.object(
            pipeline,
            "get_active_job_ids",
            return_value={"123", "456"}
        ),

        patch.object(
            pipeline,
            "update_missing_jobs",
            return_value=0
        ) as update
    ):

        matches, failed, fetched, expired = (
            pipeline.collect_jobs(companies)
        )

    update.assert_called_once_with(1, {"456"})

    assert matches == []
    assert failed == []
    assert fetched == 1
    assert expired == 0