import os
import psycopg
from dotenv import load_dotenv

load_dotenv()
def get_connection():
    return psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )
def get_companies():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT company_id, company_name, board_token
                FROM companies
                ORDER BY company_id;
            """)

            return cursor.fetchall()

def insert_job(conn, job):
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
            RETURNING job_id, OLD.job_id IS NULL AS is_new;
        """, (
            job["id"],
            job["company_id"],
            job["title"],
            job["location"]["name"],
            job["absolute_url"]
        ))
        return cursor.fetchone()
def insert_skills(conn, skills):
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
            SELECT skill_name, skill_id
            FROM skills;
        """)

        results = cursor.fetchall()

        return dict(results)
def insert_job_skills(conn, job_skills):
    with conn.cursor() as cursor:
        cursor.executemany("""
            INSERT INTO job_skills (job_id, skill_id)
            VALUES (%s, %s)
            ON CONFLICT (job_id, skill_id)
            DO NOTHING;
        """, job_skills)
def get_skill_statistics():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT
                    s.skill_name,
                    COUNT(*) AS job_count,
                    ROUND(
                        COUNT(*) * 100.0 /
                        (SELECT COUNT(*) FROM jobs
                         WHERE is_active = TRUE),
                        2
                    ) AS percentage
                FROM job_skills js
                INNER JOIN skills s
                    ON js.skill_id = s.skill_id
                INNER JOIN jobs j
                    ON js.job_id = j.job_id
                WHERE j.is_active = TRUE
                GROUP BY s.skill_name
                ORDER BY job_count DESC, s.skill_name;
            """)

            return cursor.fetchall()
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

            return {row[0] for row in results}
def update_missing_jobs(company_id, missing_ids):
    if not missing_ids:
        return 0

    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute("""
                UPDATE jobs
                SET missing_since = COALESCE(
                    missing_since, CURRENT_TIMESTAMP
                )
                WHERE company_id = %s
                AND external_job_id = ANY(%s)
                AND is_active = TRUE;
            """, (company_id, list(missing_ids)))

            cursor.execute("""
                UPDATE jobs
                SET is_active = FALSE,
                    closed_at = CURRENT_TIMESTAMP
                WHERE company_id = %s
                AND external_job_id = ANY(%s)
                AND is_active = TRUE
                AND missing_since <=
                    CURRENT_TIMESTAMP - INTERVAL '24 hours';
            """, (company_id, list(missing_ids)))
            return cursor.rowcount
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
            """, (error_message, run_id))
if __name__ == "__main__":
    statistics = get_skill_statistics()

    for skill, count, percentage in statistics:
        print(f"{skill}: {count} jobs ({percentage}%)")