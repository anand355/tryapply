from datetime import datetime
from typing import Annotated, Literal

import psycopg

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from database import get_connection


# --------------------------------------------------
# APPLICATION SETUP
# --------------------------------------------------

app = FastAPI(
    title="TrynApply API",
    version="0.4.0"
)


# --------------------------------------------------
# RESPONSE MODELS
# --------------------------------------------------

class Job(BaseModel):
    job_id: int
    company: str
    platform: str
    title: str
    location: str
    status: str
    url: str | None
    skills: list[str]


class Company(BaseModel):
    company_id: int
    company: str
    platform: str
    active_jobs: int


class SkillCount(BaseModel):
    skill: str
    job_count: int
    percentage: float


class SkillAnalytics(BaseModel):
    active_jobs: int
    jobs_with_skills: int
    jobs_without_skills: int
    skills: list[SkillCount]


class PipelineRun(BaseModel):
    run_id: int
    status: str
    started_at: datetime
    finished_at: datetime | None
    companies_attempted: int | None
    companies_failed: int | None
    jobs_fetched: int | None
    jobs_matched: int | None
    jobs_new: int | None
    jobs_expired: int | None


# --------------------------------------------------
# DATABASE QUERY FUNCTION
# --------------------------------------------------

def query_all(sql, params=()):

    with get_connection() as conn:

        with conn.cursor(
            row_factory=dict_row
        ) as cursor:

            cursor.execute(sql, params)

            return cursor.fetchall()


# --------------------------------------------------
# SHARED JOB QUERY
# --------------------------------------------------

JOB_QUERY = """
    SELECT
        v.job_id,
        c.company_name AS company,
        c.platform,
        v.title,
        v.location,
        v.status,
        v.url,

        ARRAY(
            SELECT s.skill_name
            FROM job_skills js

            JOIN skills s
                ON s.skill_id = js.skill_id

            WHERE js.job_id = v.job_id

            ORDER BY s.skill_name

        ) AS skills

    FROM visible_jobs v

    JOIN companies c
        ON c.company_id = v.company_id
"""


SORT_OPTIONS = {
    "id_desc": "v.job_id DESC",
    "id_asc": "v.job_id ASC",
    "company": "LOWER(c.company_name), v.job_id DESC",
    "title": "LOWER(v.title), v.job_id DESC"
}


# --------------------------------------------------
# FILTER HELPERS
# --------------------------------------------------

CompanyName = Annotated[str, Field(max_length=100)]
SkillName = Annotated[str, Field(max_length=80)]


def selections(values: list[str] | None) -> list[str]:

    unique = {}

    for value in values or []:

        value = value.strip()

        if value:
            unique.setdefault(value.lower(), value)

    return list(unique.values())


def placeholders(values):

    return ", ".join(
        "LOWER(%s)"
        for _ in values
    )


# --------------------------------------------------
# ERROR HANDLING
# --------------------------------------------------

@app.exception_handler(psycopg.OperationalError)
def database_unavailable(request, exc):

    return JSONResponse(
        status_code=503,
        content={"detail": "Database unavailable"}
    )


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():

    query_all("SELECT 1 AS ok")

    return {
        "status": "ok",
        "database": "connected"
    }


# --------------------------------------------------
# JOB SEARCH AND MULTIPLE FILTERS
# --------------------------------------------------

@app.get("/jobs")
def list_jobs(
    search: str = Query("", max_length=150),

    company: list[CompanyName] | None = Query(
        None,
        max_length=100
    ),

    skill: list[SkillName] | None = Query(
        None,
        max_length=100
    ),

    skill_mode: Literal["any", "all"] = "any",

    sort: Literal[
        "id_desc",
        "id_asc",
        "company",
        "title"
    ] = "id_desc",

    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0)

) -> list[Job]:

    conditions = []
    params = []

    search = search.strip()

    companies = selections(company)
    skills = selections(skill)

    # Keyword search
    if search:

        conditions.append("""
            (
                STRPOS(
                    LOWER(v.title),
                    LOWER(%s)
                ) > 0

                OR

                STRPOS(
                    LOWER(c.company_name),
                    LOWER(%s)
                ) > 0
            )
        """)

        params.extend([search, search])

    # Multiple company selection
    if companies:

        conditions.append(
            f"LOWER(c.company_name) IN "
            f"({placeholders(companies)})"
        )

        params.extend(companies)

    # Multiple skill selection
    if skills:

        matched = f"""
            FROM job_skills js

            JOIN skills s
                ON s.skill_id = js.skill_id

            WHERE js.job_id = v.job_id

            AND LOWER(s.skill_name) IN (
                {placeholders(skills)}
            )
        """

        params.extend(skills)

        # Require every selected skill
        if skill_mode == "all" and len(skills) > 1:

            conditions.append(
                f"""
                (
                    SELECT COUNT(
                        DISTINCT LOWER(s.skill_name)
                    )
                    {matched}
                ) = %s
                """
            )

            params.append(len(skills))

        # Require at least one selected skill
        else:

            conditions.append(
                f"EXISTS (SELECT 1 {matched})"
            )

    # Build final SQL query
    query = JOB_QUERY

    if conditions:

        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY " + SORT_OPTIONS[sort]

    query += " LIMIT %s OFFSET %s"

    params.extend([limit, offset])

    return query_all(query, params)


# --------------------------------------------------
# INDIVIDUAL JOB
# --------------------------------------------------

@app.get("/jobs/{job_id}")
def get_job(job_id: int) -> Job:

    rows = query_all(
        JOB_QUERY + " WHERE v.job_id = %s",
        (job_id,)
    )

    if not rows:

        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return rows[0]


# --------------------------------------------------
# COMPANIES
# --------------------------------------------------

@app.get("/companies")
def list_companies() -> list[Company]:

    return query_all("""
        SELECT
            c.company_id,
            c.company_name AS company,
            c.platform,
            COUNT(v.job_id) AS active_jobs

        FROM companies c

        LEFT JOIN visible_jobs v
            ON v.company_id = c.company_id
            AND v.status = 'Active'

        GROUP BY
            c.company_id,
            c.company_name,
            c.platform

        ORDER BY
            LOWER(c.company_name),
            c.company_id;
    """)


# --------------------------------------------------
# SKILLS
# --------------------------------------------------

@app.get("/skills")
def list_skills() -> list[str]:

    rows = query_all("""
        SELECT
            s.skill_name

        FROM skills s

        JOIN job_skills js
            ON js.skill_id = s.skill_id

        JOIN visible_jobs v
            ON v.job_id = js.job_id

        GROUP BY s.skill_name

        ORDER BY
            LOWER(s.skill_name),
            s.skill_name;
    """)

    return [
        row["skill_name"]
        for row in rows
    ]


# --------------------------------------------------
# SKILL ANALYTICS
# --------------------------------------------------

@app.get("/analytics/skills")
def skill_analytics() -> SkillAnalytics:

    rows = query_all("""
        WITH active AS (

            SELECT
                v.job_id,
                js.skill_id

            FROM visible_jobs v

            LEFT JOIN job_skills js
                ON js.job_id = v.job_id

            WHERE v.status = 'Active'
        ),

        totals AS (

            SELECT
                COUNT(DISTINCT job_id) AS total,

                COUNT(DISTINCT job_id)
                    FILTER (
                        WHERE skill_id IS NOT NULL
                    ) AS tagged

            FROM active
        ),

        counts AS (

            SELECT
                s.skill_name,
                COUNT(*) AS job_count

            FROM active a

            JOIN skills s
                ON s.skill_id = a.skill_id

            GROUP BY s.skill_name
        )

        SELECT
            t.total,
            t.tagged,
            c.skill_name,
            c.job_count

        FROM totals t

        LEFT JOIN counts c
            ON TRUE

        ORDER BY
            c.job_count DESC,
            c.skill_name;
    """)

    total = rows[0]["total"]
    tagged = rows[0]["tagged"]

    return SkillAnalytics(

        active_jobs=total,

        jobs_with_skills=tagged,

        jobs_without_skills=total - tagged,

        skills=[

            SkillCount(
                skill=row["skill_name"],

                job_count=row["job_count"],

                percentage=round(
                    100 * row["job_count"] / tagged,
                    2
                )
            )

            for row in rows

            if tagged and row["skill_name"] is not None
        ]
    )


# --------------------------------------------------
# PIPELINE HISTORY
# --------------------------------------------------

@app.get("/pipeline/runs")
def list_runs(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0)

) -> list[PipelineRun]:

    return query_all("""
        SELECT
            run_id,
            status,
            started_at,
            finished_at,
            companies_attempted,
            companies_failed,
            jobs_fetched,
            jobs_matched,
            jobs_new,
            jobs_expired

        FROM pipeline_runs

        ORDER BY run_id DESC

        LIMIT %s OFFSET %s;
    """, (
        limit,
        offset
    ))

@app.get("/jobs/{job_id}/details")
def job_details(job_id: int):

    rows = query_all("""
        SELECT
            j.posting_text AS description,
            j.posting_employment AS employment,
            v.status,
            v.url
        FROM visible_jobs v
        JOIN jobs j
            ON j.job_id = v.job_id
        WHERE v.job_id = %s
    """, (job_id,))

    if not rows:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return rows[0]
