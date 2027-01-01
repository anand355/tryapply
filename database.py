import os
import psycopg

from dotenv import load_dotenv


load_dotenv()


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_connection():

    # Cloud settings are isolated from local PostgreSQL configuration.
    from os import environ as _env
    _url = _env.get("TRYNAPPLY_DATABASE_URL")
    if _url:
        from psycopg import connect as _connect
        _db = _connect(_url, sslmode="require", connect_timeout=12, prepare_threshold=None)
        if _env.get("VERCEL") == "1":
            _db.read_only = True
        return _db
    if _env.get("VERCEL") == "1":
        from psycopg import OperationalError as _missing
        raise _missing("TRYNAPPLY_DATABASE_URL missing")

    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )


# --------------------------------------------------
# COMPANY MANAGEMENT
# --------------------------------------------------

def get_companies():
    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    company_id,
                    company_name,
                    board_token,
                    platform
                FROM companies
                ORDER BY company_id;
            """)

            return cursor.fetchall()


# --------------------------------------------------
# JOB MANAGEMENT
# --------------------------------------------------

def _upsert_job(conn, job):
    with conn.cursor() as cursor:

        cursor.execute("""
            INSERT INTO jobs (
                external_job_id,
                company_id,
                title,
                location,
                url
            )
            VALUES (%s, %s, %s, %s, %s)

            ON CONFLICT (company_id, external_job_id)

            DO UPDATE SET
                title = EXCLUDED.title,
                location = EXCLUDED.location,
                url = EXCLUDED.url,
                last_seen = CURRENT_TIMESTAMP,
                is_active = TRUE,
                missing_since = NULL,
                closed_at = NULL

            RETURNING
                job_id,
                OLD.job_id IS NULL AS is_new;
        """, (
            str(job["id"]),
            job["company_id"],
            job["title"],
            job["location"]["name"],
            job["absolute_url"]
        ))

        return cursor.fetchone()


# --------------------------------------------------
# SKILL MANAGEMENT
# --------------------------------------------------

def insert_skills(conn, skills):

    if not skills:
        return

    with conn.cursor() as cursor:

        cursor.executemany("""
            INSERT INTO skills (skill_name)
            VALUES (%s)

            ON CONFLICT (skill_name)
            DO NOTHING;
        """, [(skill,) for skill in skills])


def get_skill_ids(conn):
    with conn.cursor() as cursor:

        cursor.execute("""
            SELECT
                skill_name,
                skill_id
            FROM skills;
        """)

        results = cursor.fetchall()

        return dict(results)


def insert_job_skills(conn, job_skills):

    if not job_skills:
        return

    with conn.cursor() as cursor:

        cursor.executemany("""
            INSERT INTO job_skills (
                job_id,
                skill_id
            )
            VALUES (%s, %s)

            ON CONFLICT (job_id, skill_id)
            DO NOTHING;
        """, job_skills)


# --------------------------------------------------
# SKILL SYNCHRONISATION
# --------------------------------------------------

def sync_job_skills(conn, skills_by_job):

    if not skills_by_job:
        return 0, 0

    # Collect all unique skill names
    names = sorted({
        skill
        for skills in skills_by_job.values()
        for skill in skills
    })

    # Insert any newly discovered skills
    if names:
        insert_skills(conn, names)

    skill_ids = get_skill_ids(conn)

    # Relationships that should exist
    wanted = {
        (job_id, skill_ids[skill])
        for job_id, skills in skills_by_job.items()
        for skill in skills
    }

    with conn.cursor() as cursor:

        # Retrieve existing relationships
        cursor.execute("""
            SELECT
                job_id,
                skill_id
            FROM job_skills
            WHERE job_id = ANY(%s);
        """, (list(skills_by_job),))

        existing = set(cursor.fetchall())

        # Calculate relationship differences
        added = wanted - existing
        removed = existing - wanted

        # Remove outdated relationships
        if removed:

            cursor.executemany("""
                DELETE FROM job_skills
                WHERE job_id = %s
                AND skill_id = %s;
            """, sorted(removed))

        # Insert new relationships
        if added:
            insert_job_skills(conn, sorted(added))

    return len(added), len(removed)


# --------------------------------------------------
# SKILL ANALYTICS
# --------------------------------------------------

def get_skill_statistics():

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    s.skill_name,
                    COUNT(*) AS job_count,

                    ROUND(
                        COUNT(*) * 100.0 /
                        NULLIF(
                            (
                                SELECT COUNT(*)
                                FROM jobs
                                WHERE is_active = TRUE
                            ),
                            0
                        ),
                        2
                    ) AS percentage

                FROM job_skills js

                INNER JOIN skills s
                    ON js.skill_id = s.skill_id

                INNER JOIN jobs j
                    ON js.job_id = j.job_id

                WHERE j.is_active = TRUE

                GROUP BY s.skill_name

                ORDER BY
                    job_count DESC,
                    s.skill_name;
            """)

            return cursor.fetchall()


# --------------------------------------------------
# JOB LIFECYCLE MANAGEMENT
# --------------------------------------------------

def get_active_job_ids(company_id):

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT external_job_id
                FROM jobs
                WHERE company_id = %s
                AND is_active = TRUE;
            """, (company_id,))

            results = cursor.fetchall()

            return {
                str(row[0])
                for row in results
            }


def update_missing_jobs(company_id, missing_ids):

    if not missing_ids:
        return 0

    missing_ids = [
        str(job_id)
        for job_id in missing_ids
    ]

    with get_connection() as conn:
        with conn.cursor() as cursor:

            # Record when a job first disappears
            cursor.execute("""
                UPDATE jobs

                SET missing_since = COALESCE(
                    missing_since,
                    CURRENT_TIMESTAMP
                )

                WHERE company_id = %s
                AND external_job_id = ANY(%s)
                AND is_active = TRUE;
            """, (
                company_id,
                missing_ids
            ))

            # Close jobs missing for at least 24 hours
            cursor.execute("""
                UPDATE jobs

                SET
                    is_active = FALSE,
                    closed_at = CURRENT_TIMESTAMP

                WHERE company_id = %s
                AND external_job_id = ANY(%s)
                AND is_active = TRUE
                AND missing_since <=
                    CURRENT_TIMESTAMP - INTERVAL '24 hours';
            """, (
                company_id,
                missing_ids
            ))

            return cursor.rowcount


# --------------------------------------------------
# PIPELINE MONITORING
# --------------------------------------------------

def start_pipeline_run():

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                INSERT INTO pipeline_runs
                DEFAULT VALUES
                RETURNING run_id;
            """)

            return cursor.fetchone()[0]


def finish_pipeline_run(
    run_id,
    companies_attempted,
    companies_failed,
    jobs_fetched,
    jobs_matched,
    jobs_new,
    jobs_expired,
    status,
    error_message=None
):

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                UPDATE pipeline_runs

                SET
                    finished_at = CURRENT_TIMESTAMP,
                    companies_attempted = %s,
                    companies_failed = %s,
                    jobs_fetched = %s,
                    jobs_matched = %s,
                    jobs_new = %s,
                    jobs_expired = %s,
                    status = %s,
                    error_message = %s

                WHERE run_id = %s;
            """, (
                companies_attempted,
                companies_failed,
                jobs_fetched,
                jobs_matched,
                jobs_new,
                jobs_expired,
                status,
                error_message,
                run_id
            ))


def fail_pipeline_run(run_id, error_message):

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                UPDATE pipeline_runs

                SET
                    finished_at = CURRENT_TIMESTAMP,
                    status = 'FAILED',
                    error_message = %s

                WHERE run_id = %s
                AND status = 'RUNNING';
            """, (
                error_message,
                run_id
            ))


# --------------------------------------------------
# DATABASE STATISTICS
# --------------------------------------------------

if __name__ == "__main__":

    statistics = get_skill_statistics()

    for skill, count, percentage in statistics:

        print(
            f"{skill}: {count} jobs "
            f"({percentage}%)"
        )

def posting_text(raw):
    from html import unescape
    from html.parser import HTMLParser

    class Reader(HTMLParser):

        def __init__(self):
            super().__init__()
            self.parts = []
            self.skip = False

        def handle_starttag(self, tag, attrs):

            if tag in ("script", "style"):
                self.skip = True

            if tag == "li":
                self.parts.append("\n- ")

            elif tag in "p div br section h1 h2 h3 h4 h5 h6 tr".split():
                self.parts.append("\n")

        def handle_endtag(self, tag):

            if tag in ("script", "style"):
                self.skip = False

            if tag in "p div li section h1 h2 h3 h4 h5 h6 tr".split():
                self.parts.append("\n")

        def handle_data(self, text):
            if not self.skip:
                self.parts.append(text)

    parser = Reader()

    parser.feed(
        unescape(raw or "").replace("\x00", "")
    )

    parser.close()

    lines = (
        " ".join(s.split())
        for s in "".join(parser.parts).splitlines()
    )

    return "\n".join(filter(None, lines)) or None


def insert_job(conn, job):

    job_id, is_new = _upsert_job(conn, job)

    text = posting_text(job.get("content"))

    kind = (
        job.get("employment") or ""
    ).strip() or None

    if text or kind:

        conn.execute("""
            UPDATE jobs
            SET
                posting_text = COALESCE(
                    %s, posting_text
                ),
                posting_employment = COALESCE(
                    %s, posting_employment
                )
            WHERE job_id = %s
        """, (text, kind, job_id))

    return job_id, is_new
