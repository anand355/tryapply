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

def error_hint(error):
    # Driver messages can contain the connection string. Log only fixed labels.
    message = str(error).lower()
    for patterns, hint in (
        (("password authentication failed", "authentication failed", "no password supplied",
          "password is incorrect", "role does not exist"), "Authentication failed. Recopy the direct URL for the selected role."),
        (("could not translate host", "resolve host", "name resolution", "name or service not known",
          "getaddrinfo", "nodename nor servname"), "DNS lookup failed. Check the direct Neon hostname."),
        (("endpoint id", "endpoint not found", "endpoint is disabled", "endpoint is not found",
          "compute is disabled"), "Check the selected Neon branch and compute endpoint."),
        (("ip address", "ip allow", "not allowed to connect", "network access", "pg_hba.conf"),
         "Access denied. Check the Neon network access policy for this runner."),
        (("channel binding", "ssl", "certificate", "tls"), "TLS or channel binding failed. Keep the original Neon TLS options."),
        (("timeout", "timed out"), "Connection timed out. Check the compute status and retry."),
        (("connection refused", "network is unreachable", "no route to host"), "The runner could not reach the database."),
        (("does not exist", "not found"), "The requested database, role or object was not found."),
        (("permission denied", "must be owner", "insufficient privilege"), "Check the database role's permissions."),
        (("invalid uri", "invalid connection", "invalid percent", "invalid dsn", "invalid value"),
         "Invalid connection settings. Copy the unmodified direct URL from Neon."),
    ):
        if any(pattern in message for pattern in patterns):
            return hint
    return "Check the Neon dashboard and database logs for this run."


def setup():
    import psycopg
    url = os.environ.get("TRYNAPPLY_DATABASE_URL","")
    parsed = urlsplit(url)
    if (parsed.scheme not in {"postgres", "postgresql"} or not parsed.username
            or not parsed.password or not parsed.password.strip("*")
            or not parsed.path.strip("/") or parsed.fragment
            or any(c.isspace() for c in url) or url.endswith(("'", '"'))):
        raise SystemExit("Check TRYNAPPLY_DATABASE_URL. Copy the direct URI with the actual password, without quotes, spaces or a psql command.")
    host = parsed.hostname or ""
    if not host.endswith(".neon.tech") or "-pooler." in host:
        raise SystemExit("Use the direct Neon connection string for GitHub Actions. Turn pooling off in the Connect window.")
    print("Connecting to Neon...", flush=True)
    with psycopg.connect(url, connect_timeout=15, sslmode="require",prepare_threshold=None) as conn:
        print("Connected. Checking the public schema...", flush=True)
        tables = {row[0] for row in conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname='public'")}
        if not tables and "--init" in sys.argv:
            occupied=conn.execute("SELECT EXISTS(SELECT FROM pg_class WHERE relnamespace='public'::regnamespace)").fetchone()[0]
            if occupied:
                raise SystemExit("Use an empty Neon database. Existing objects detected.")
            print("Loading schema.sql...", flush=True)
            conn.execute(statements("schema.sql"))
            conn.execute("SET LOCAL search_path TO public")
            print("Loading seed.sql...", flush=True)
            conn.execute(statements("seed.sql"))
            tables = {row[0] for row in conn.execute(
                "SELECT tablename FROM pg_tables WHERE schemaname='public'")}
        print("Verifying tables, view and company count...", flush=True)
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
        print(error_hint(err))
        sys.exit(1)
