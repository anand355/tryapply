from unittest.mock import patch, Mock, call
from unittest import TestCase

import requests
import fetch_jobs as f


class TestMatchingRetry(TestCase):

    def test_titles(self):

        for title in [
            "AI Research",
            "IT Support",
            "QA Engineer",
            "Data Scientist",
            "Quantitative Researcher",
            "Software Engineer",
            "Systems Analyst"
        ]:
            assert f.is_match(
                dict(
                    title=title+" Intern",
                    location={"name":"SG"}
                )
            )

        for title in [
            "Audit Intern",
            "Retail Intern",
            "AI Marketing Intern"
        ]:
            assert not f.is_match(
                dict(title=title, location={"name":"SG"})
            )


    def test_location_and_employment(self):

        assert not f.is_match(
            dict(
                title="AI Research Intern",
                location={"name":"London"}
            )
        )

        assert not f.is_match(
            dict(
                title="AI Engineer",
                location={"name":"SG"}
            )
        )

        assert f.is_match(
            dict(
                title="AI Engineer",
                location={"name":"SG"},
                employment="Intern"
            )
        )


    def test_recovery(self):

        errors = [
            requests.ReadTimeout(),
            requests.HTTPError(
                response=Mock(status_code=503)
            )
        ]

        with (
            patch.object(
                f, "fetch_jobs",
                side_effect=errors + [[1]]
            ),
            patch.object(f, "sleep") as sleep
        ):

            assert f.fetch_with_retry(
                "lever", "demo"
            ) == [1]

            assert sleep.call_args_list == [
                call(1), call(2)
            ]


    def test_no_expiry_on_timeout(self):

        with (
            patch.object(
                f, "fetch_jobs",
                side_effect=requests.ReadTimeout()
            ) as fetch,
            patch.object(f, "sleep"),
            patch.object(
                f, "update_missing_jobs"
            ) as expire
        ):

            result = f.collect_jobs([
                (1, "Demo", "demo", "lever")
            ])

            assert result == (
                [], ["Demo [lever]"], 0, 0
            )

            assert fetch.call_count == 3

            expire.assert_not_called()


    def test_no_retry_on_404(self):

        error = requests.HTTPError(
            response=Mock(status_code=404)
        )

        with patch.object(
            f, "fetch_jobs", side_effect=error
        ) as fetch:

            with self.assertRaises(requests.HTTPError):
                f.fetch_with_retry("lever", "demo")

            assert fetch.call_count == 1
