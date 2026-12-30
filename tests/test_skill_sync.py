from database import (
    get_connection,
    sync_job_skills
)


def test_skill_synchronisation():

    with get_connection() as conn:

        # Create temporary testing tables
        with conn.cursor() as cursor:

            cursor.execute("""
                CREATE TEMP TABLE skills (
                    skill_id INTEGER
                        GENERATED ALWAYS AS IDENTITY
                        PRIMARY KEY,

                    skill_name TEXT UNIQUE NOT NULL

                ) ON COMMIT DROP;
            """)

            cursor.execute("""
                CREATE TEMP TABLE job_skills (
                    job_id INTEGER NOT NULL,

                    skill_id INTEGER NOT NULL,

                    PRIMARY KEY (job_id, skill_id)

                ) ON COMMIT DROP;
            """)

        # Test initial insertion
        added, removed = sync_job_skills(
            conn,
            {
                1: ["Python", "Java"],
                2: ["Java"]
            }
        )

        assert added == 3
        assert removed == 0

        # Test replacing Java with SQL
        added, removed = sync_job_skills(
            conn,
            {
                1: ["Python", "SQL"]
            }
        )

        assert added == 1
        assert removed == 1

        # Verify the correct skills were stored
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT s.skill_name

                FROM job_skills js

                JOIN skills s
                    ON js.skill_id = s.skill_id

                WHERE js.job_id = 1

                ORDER BY s.skill_name;
            """)

            assert cursor.fetchall() == [
                ("Python",),
                ("SQL",)
            ]

        # Test repeated unchanged data
        added, removed = sync_job_skills(
            conn,
            {
                1: ["Python", "SQL"]
            }
        )

        assert added == 0
        assert removed == 0

        # Test removing all skills
        added, removed = sync_job_skills(
            conn,
            {
                1: []
            }
        )

        assert added == 0
        assert removed == 2

        # Ensure unrelated jobs remain untouched
        with conn.cursor() as cursor:

            cursor.execute("""
                SELECT
                    js.job_id,
                    s.skill_name

                FROM job_skills js

                JOIN skills s
                    ON js.skill_id = s.skill_id;
            """)

            assert cursor.fetchall() == [
                (2, "Java")
            ]


def test_empty_skill_sync():

    with get_connection() as conn:

        added, removed = sync_job_skills(
            conn,
            {}
        )

        assert added == 0
        assert removed == 0