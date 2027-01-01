"""Initialise a dedicated, empty Neon database once, using trusted repo SQL."""
from pathlib import Path
import os
import re
import sys
from urllib.parse import urlsplit

TABLES = {"jobs","companies","skills","job_skills","pipeline_runs"}

def statements(name):
    sql = Path(name).read_text(encoding="utf-8-sig")
    # Do not execute psql client commands. Recent schema-only dumps include guards.
    sql = re.sub(r"(?m)^\\(?:un)?restrict[ \t]+[A-Za-z0-9]+[ \t]*$", "", sql)
    if re.search(r"(?m)^\s*\\",sql) or re.search(r"(?im)^\s*(DROP|TRUNCATE|DELETE|COMMIT|ROLLBACK)\b",sql):
        raise ValueError("Unexpected SQL or psql command")
    sql = re.sub(r"(?im)^CREATE SCHEMA public;", "CREATE SCHEMA IF NOT EXISTS public;", sql)
    sql = re.sub(r"(?im)^SET transaction_timeout = 0;", "", sql)
    return sql

def setup():
    import psycopg
    url = os.environ.get("TRYNAPPLY_DATABASE_URL","")
    host = urlsplit(url).hostname or ""
    if not host.endswith(".neon.tech") or "-pooler." in host:
        raise SystemExit("Use the direct Neon connection string for GitHub Actions. Turn pooling off in the Connect window.")
    with psycopg.connect(url, connect_timeout=15, sslmode="require",prepare_threshold=None) as conn:
        tables = {row[0] for row in conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname='public'")}
        if not tables and "--init" in sys.argv:
            occupied=conn.execute("SELECT EXISTS(SELECT FROM pg_class WHERE relnamespace='public'::regnamespace)").fetchone()[0]
            if occupied:
                raise SystemExit("Use an empty Neon database. Existing objects detected.")
            conn.execute(statements("schema.sql"))
            conn.execute("SET LOCAL search_path TO public")
            conn.execute(statements("seed.sql"))
            tables = {row[0] for row in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname='public'")}
        if not TABLES.issubset(tables):
            raise SystemExit("Schema missing or incomplete. For a new empty project run the workflow once with Initialise selected.")
        conn.execute("SELECT posting_text, posting_employment FROM public.jobs LIMIT 0")
        conn.execute("SELECT job_id FROM public.visible_jobs LIMIT 0")
        n = conn.execute("SELECT count(*) FROM public.companies").fetchone()[0]
        if not n:
            raise SystemExit("No companies in the database. Check seed.sql.")
        print("Database ready. Companies:", n)

if __name__ == "__main__":
    try:
        setup()
    except Exception as err:
        print("Neon setup failed:", type(err).__name__, getattr(err,"sqlstate",None))
        sys.exit(1)
