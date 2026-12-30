from unittest import TestCase
from unittest.mock import patch

import psycopg

from fastapi.testclient import TestClient

import api


# --------------------------------------------------
# SAMPLE JOB DATA
# --------------------------------------------------

JOB = {
    "job_id": 7,
    "company": "Demo",
    "platform": "lever",
    "title": "Software Intern",
    "location": "Singapore",
    "status": "Active",
    "url": "https://example.org/7",
    "skills": ["Java", "Python"]
}


# --------------------------------------------------
# API TESTS
# --------------------------------------------------

class TestAPI(TestCase):

    def setUp(self):

        self.client = TestClient(api.app)

        self.addCleanup(self.client.close)

        patcher = patch.object(
            api,
            "query_all",
            return_value=[]
        )

        self.query = patcher.start()

        self.addCleanup(patcher.stop)


    # --------------------------------------------------
    # REUSABLE GET REQUEST
    # --------------------------------------------------

    def get_json(self, path):

        response = self.client.get(path)

        self.assertEqual(
            response.status_code,
            200,
            response.text
        )

        return response.json()


    # --------------------------------------------------
    # TEST 1 - HEALTH CHECK
    # --------------------------------------------------

    def test_health(self):

        data = self.get_json("/health")

        self.assertEqual(
            data["database"],
            "connected"
        )

        self.assertEqual(
            data["status"],
            "ok"
        )

        self.query.assert_called_once()


    # --------------------------------------------------
    # TEST 2 - DATABASE FAILURE
    # --------------------------------------------------

    def test_database_unavailable(self):

        self.query.side_effect = (
            psycopg.OperationalError(
                "Simulated database failure"
            )
        )

        response = self.client.get("/health")

        self.assertEqual(
            response.status_code,
            503
        )

        self.assertEqual(
            response.json(),
            {
                "detail": "Database unavailable"
            }
        )


    # --------------------------------------------------
    # TEST 3 - SEARCH AND FILTERING
    # --------------------------------------------------

    def test_job_filters(self):

        self.query.return_value = [JOB]

        data = self.get_json(
            "/jobs?"
            "search=Software"
            "&company=Demo"
            "&skill=Java"
            "&sort=title"
            "&limit=5"
            "&offset=1"
        )

        self.assertEqual(data, [JOB])

        sql, params = self.query.call_args.args

        self.assertEqual(
            params,
            [
                "Software",
                "Software",
                "Demo",
                "Java",
                5,
                1
            ]
        )

        self.assertIn(
            "ORDER BY LOWER(v.title)",
            sql
        )


    # --------------------------------------------------
    # TEST 4 - INVALID INPUTS
    # --------------------------------------------------

    def test_invalid_input(self):

        invalid_paths = [
            "/jobs?limit=0",
            "/jobs?limit=101",
            "/jobs?offset=-1",
            "/jobs?sort=unknown",
            "/jobs/abc",
            "/pipeline/runs?limit=101"
        ]

        for path in invalid_paths:

            with self.subTest(path=path):

                response = self.client.get(path)

                self.assertEqual(
                    response.status_code,
                    422
                )

        self.query.assert_not_called()


    # --------------------------------------------------
    # TEST 5 - INDIVIDUAL JOB
    # --------------------------------------------------

    def test_get_job(self):

        self.query.return_value = [JOB]

        data = self.get_json("/jobs/7")

        self.assertEqual(data, JOB)

        self.assertEqual(
            self.query.call_args.args[1],
            (7,)
        )


    # --------------------------------------------------
    # TEST 6 - MISSING JOB
    # --------------------------------------------------

    def test_missing_job(self):

        response = self.client.get("/jobs/999")

        self.assertEqual(
            response.status_code,
            404
        )

        self.assertEqual(
            response.json(),
            {
                "detail": "Job not found"
            }
        )


    # --------------------------------------------------
    # TEST 7 - COMPANIES
    # --------------------------------------------------

    def test_companies(self):

        self.query.return_value = [
            {
                "company_id": 1,
                "company": "Demo",
                "platform": "lever",
                "active_jobs": 0
            }
        ]

        data = self.get_json("/companies")

        self.assertEqual(len(data), 1)

        self.assertEqual(
            data[0]["company"],
            "Demo"
        )

        self.assertEqual(
            data[0]["active_jobs"],
            0
        )


    # --------------------------------------------------
    # TEST 8 - SKILLS
    # --------------------------------------------------

    def test_skills(self):

        self.query.return_value = [
            {"skill_name": "C++"},
            {"skill_name": "Python"}
        ]

        data = self.get_json("/skills")

        self.assertEqual(
            data,
            ["C++", "Python"]
        )


    # --------------------------------------------------
    # TEST 9 - SKILL ANALYTICS
    # --------------------------------------------------

    def test_skill_analytics(self):

        self.query.return_value = [
            {
                "total": 20,
                "tagged": 19,
                "skill_name": "Python",
                "job_count": 13
            }
        ]

        data = self.get_json("/analytics/skills")

        self.assertEqual(
            data["active_jobs"],
            20
        )

        self.assertEqual(
            data["jobs_with_skills"],
            19
        )

        self.assertEqual(
            data["jobs_without_skills"],
            1
        )

        self.assertEqual(
            data["skills"][0]["percentage"],
            68.42
        )


    # --------------------------------------------------
    # TEST 10 - NO DETECTED SKILLS
    # --------------------------------------------------

    def test_no_skills(self):

        self.query.return_value = [
            {
                "total": 2,
                "tagged": 0,
                "skill_name": None,
                "job_count": None
            }
        ]

        data = self.get_json("/analytics/skills")

        self.assertEqual(
            data["skills"],
            []
        )

        self.assertEqual(
            data["jobs_without_skills"],
            2
        )


    # --------------------------------------------------
    # TEST 11 - PIPELINE HISTORY
    # --------------------------------------------------

    def test_pipeline_runs(self):

        self.query.return_value = [
            {
                "run_id": 1,
                "status": "RUNNING",
                "started_at": "2026-12-30T10:00:00+08:00",
                "finished_at": None,
                "companies_attempted": 0,
                "companies_failed": 0,
                "jobs_fetched": 0,
                "jobs_matched": 0,
                "jobs_new": 0,
                "jobs_expired": 0
            }
        ]

        runs = self.get_json(
            "/pipeline/runs?limit=1"
        )

        self.assertEqual(
            runs[0]["status"],
            "RUNNING"
        )

        self.assertIsNone(
            runs[0]["finished_at"]
        )

        self.assertEqual(
            self.query.call_args.args[1],
            (1, 0)
        )