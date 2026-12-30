import pytest
import database

from contextlib import nullcontext

from database import (
    get_connection,
    get_companies,
    get_skill_ids,
    insert_job,
    update_missing_jobs
)


# Test database connectivity
def test_database_connection():
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1;")

            result = cursor.fetchone()

            assert result == (1,)


# Test company retrieval and recruitment platforms
def test_get_companies():
    companies = get_companies()

    assert isinstance(companies, list)
    assert len(companies) > 0

    for company_id, company_name, board_token, platform in companies:

        assert isinstance(company_id, int)
        assert isinstance(company_name, str)
        assert isinstance(board_token, str)
        assert isinstance(platform, str)

        assert company_name.strip() != ""
        assert board_token.strip() != ""

        assert platform in (
            "greenhouse",
            "lever",
            "ashby"
        )


# Test skill dictionary retrieval
def test_get_skill_ids():
    with get_connection() as conn:

        skill_ids = get_skill_ids(conn)

        assert isinstance(skill_ids, dict)
        assert len(skill_ids) > 0

        for skill_name, skill_id in skill_ids.items():

            assert isinstance(skill_name, str)
            assert isinstance(skill_id, int)
            assert skill_name.strip() != ""


# Create temporary jobs table
@pytest.fixture
def test_conn():
    with get_connection() as conn:

        conn.execute("""
            CREATE TEMP TABLE jobs
            (LIKE public.jobs INCLUDING ALL);
        """)

        conn.execute("""
            SET LOCAL search_path TO pg_temp;
        """)

        yield conn


# Create sample job
@pytest.fixture
def sample_job():
    return {
        "id": 9999999999,
        "company_id": 1,
        "title": "Software Engineering Intern",
        "location": {
            "name": "Singapore"
        },
        "absolute_url": "https://example.com/test-job"
    }


# Test new job insertion
def test_insert_job(test_conn, sample_job):

    job_id, is_new = insert_job(
        test_conn,
        sample_job
    )

    assert isinstance(job_id, int)
    assert is_new is True

    with test_conn.cursor() as cursor:

        cursor.execute("""
            SELECT title, location
            FROM jobs
            WHERE job_id = %s;
        """, (job_id,))

        result = cursor.fetchone()

        assert result == (
            "Software Engineering Intern",
            "Singapore"
        )


# Test duplicate prevention
def test_duplicate_job(test_conn, sample_job):

    job_id_1, is_new_1 = insert_job(
        test_conn,
        sample_job
    )

    job_id_2, is_new_2 = insert_job(
        test_conn,
        sample_job
    )

    assert is_new_1 is True
    assert is_new_2 is False

    assert job_id_1 == job_id_2

    with test_conn.cursor() as cursor:

        cursor.execute("""
            SELECT COUNT(*)
            FROM jobs;
        """)

        count = cursor.fetchone()[0]

        assert count == 1


# Test transaction rollback
def test_transaction_rollback(test_conn, sample_job):

    with pytest.raises(RuntimeError):

        with test_conn.transaction():

            insert_job(test_conn, sample_job)

            raise RuntimeError("Simulated failure")

    with test_conn.cursor() as cursor:

        cursor.execute("""
            SELECT COUNT(*)
            FROM jobs;
        """)

        count = cursor.fetchone()[0]

        assert count == 0


# Redirect expiry functions to temporary table
@pytest.fixture
def expiry_conn(test_conn, monkeypatch):

    monkeypatch.setattr(
        database,
        "get_connection",
        lambda: nullcontext(test_conn)
    )

    return test_conn


# Test newly missing job
def test_missing_job(expiry_conn, sample_job):

    job_id, _ = insert_job(
        expiry_conn,
        sample_job
    )

    expired = update_missing_jobs(
        sample_job["company_id"],
        {sample_job["id"]}
    )

    assert expired == 0

    with expiry_conn.cursor() as cursor:

        cursor.execute("""
            SELECT
                is_active,
                missing_since,
                closed_at
            FROM jobs
            WHERE job_id = %s;
        """, (job_id,))

        is_active, missing_since, closed_at = cursor.fetchone()

        assert is_active is True
        assert missing_since is not None
        assert closed_at is None


# Test expiry after 24 hours
def test_job_expiry(expiry_conn, sample_job):

    job_id, _ = insert_job(
        expiry_conn,
        sample_job
    )

    with expiry_conn.cursor() as cursor:

        cursor.execute("""
            UPDATE jobs
            SET missing_since =
                CURRENT_TIMESTAMP - INTERVAL '25 hours'
            WHERE job_id = %s;
        """, (job_id,))

    expired = update_missing_jobs(
        sample_job["company_id"],
        {sample_job["id"]}
    )

    assert expired == 1

    with expiry_conn.cursor() as cursor:

        cursor.execute("""
            SELECT is_active, closed_at
            FROM jobs
            WHERE job_id = %s;
        """, (job_id,))

        is_active, closed_at = cursor.fetchone()

        assert is_active is False
        assert closed_at is not None


# Test reactivation of closed jobs
def test_job_reactivation(expiry_conn, sample_job):

    job_id, _ = insert_job(
        expiry_conn,
        sample_job
    )

    with expiry_conn.cursor() as cursor:

        cursor.execute("""
            UPDATE jobs
            SET
                is_active = FALSE,
                missing_since =
                    CURRENT_TIMESTAMP - INTERVAL '2 days',
                closed_at = CURRENT_TIMESTAMP
            WHERE job_id = %s;
        """, (job_id,))

    returned_id, is_new = insert_job(
        expiry_conn,
        sample_job
    )

    assert returned_id == job_id
    assert is_new is False

    with expiry_conn.cursor() as cursor:

        cursor.execute("""
            SELECT
                is_active,
                missing_since,
                closed_at
            FROM jobs
            WHERE job_id = %s;
        """, (job_id,))

        is_active, missing_since, closed_at = cursor.fetchone()

        assert is_active is True
        assert missing_since is None
        assert closed_at is None


# Create temporary testing view
@pytest.fixture
def visible_conn(test_conn):

    test_conn.execute(
        "SET LOCAL search_path TO public, pg_temp;"
    )

    view_definition = test_conn.execute("""
        SELECT pg_get_viewdef(
            'public.visible_jobs'::regclass
        );
    """).fetchone()[0]

    test_conn.execute(
        "SET LOCAL search_path TO pg_temp;"
    )

    test_conn.execute(
        "CREATE TEMP VIEW visible_jobs AS " + view_definition
    )

    return test_conn


# Test active job visibility
def test_active_job_visible(visible_conn, sample_job):

    job_id, _ = insert_job(
        visible_conn,
        sample_job
    )

    result = visible_conn.execute("""
        SELECT status, url
        FROM visible_jobs
        WHERE job_id = %s;
    """, (job_id,)).fetchone()

    assert result == (
        "Active",
        sample_job["absolute_url"]
    )


# Test pending job visibility
def test_pending_job_visible(visible_conn, sample_job):

    job_id, _ = insert_job(
        visible_conn,
        sample_job
    )

    visible_conn.execute("""
        UPDATE jobs
        SET missing_since = CURRENT_TIMESTAMP
        WHERE job_id = %s;
    """, (job_id,))

    result = visible_conn.execute("""
        SELECT status, url
        FROM visible_jobs
        WHERE job_id = %s;
    """, (job_id,)).fetchone()

    assert result == ("Pending", None)


# Test recently closed job visibility
def test_recently_closed_job_visible(visible_conn, sample_job):

    job_id, _ = insert_job(
        visible_conn,
        sample_job
    )

    visible_conn.execute("""
        UPDATE jobs
        SET
            is_active = FALSE,
            closed_at =
                CURRENT_TIMESTAMP - INTERVAL '6 days'
        WHERE job_id = %s;
    """, (job_id,))

    result = visible_conn.execute("""
        SELECT status, url
        FROM visible_jobs
        WHERE job_id = %s;
    """, (job_id,)).fetchone()

    assert result == ("Closed", None)


# Test seven-day visibility rule
def test_old_closed_job_hidden(visible_conn, sample_job):

    job_id, _ = insert_job(
        visible_conn,
        sample_job
    )

    visible_conn.execute("""
        UPDATE jobs
        SET
            is_active = FALSE,
            closed_at =
                CURRENT_TIMESTAMP - INTERVAL '7 days'
        WHERE job_id = %s;
    """, (job_id,))

    result = visible_conn.execute("""
        SELECT job_id
        FROM visible_jobs
        WHERE job_id = %s;
    """, (job_id,)).fetchone()

    assert result is None

    original_job = visible_conn.execute("""
        SELECT job_id
        FROM jobs
        WHERE job_id = %s;
    """, (job_id,)).fetchone()

    assert original_job is not None


# Test UUID-style external job IDs
def test_uuid_job_id(test_conn, sample_job):

    sample_job["id"] = "0b610536-94c4-4a42-b937-c163ea2cc8a1"

    job_id, is_new = insert_job(
        test_conn,
        sample_job
    )

    assert is_new is True

    result = test_conn.execute("""
        SELECT external_job_id
        FROM jobs
        WHERE job_id = %s;
    """, (job_id,)).fetchone()

    assert result[0] == sample_job["id"]
