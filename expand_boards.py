"""TrynApply board expansion. Run from the project root. Default is a read-only preview.

python expand_boards.py --target 100
python expand_boards.py --target 100 --apply

--apply inserts new companies and appends equivalent SQL to seed.sql.
Existing companies, jobs, bookmark IDs, and keyword settings are never rewritten.
The separate fetch_jobs.py pipeline populates job listings.
"""
import argparse
import json
import os
import re
from job_matching import is_tech_title
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlsplit

# Public recruiting board identifiers, not promises of active internships.
# Preserve token spelling in API requests. Deduplicate case-insensitively.
PRIMARY = """
g simplifynext SimplifyNext
g temus Temus
g dymonasiacapitalsingaporepteltd Dymon Asia
g ambiqmicroinc Ambiq
g constructortech Constructor Tech
g reolink Reolink
g drweng DRW
g point72 Point72
g quberesearchandtechnologies Qube Research & Technologies
g engineersgate Engineers Gate
g xtxmarketstechnologies XTX Markets
g gravitonresearchcapital Graviton Research Capital
g dvtrading DV Trading
g okx OKX
g binance Binance
g asteralabs Astera Labs
g geotab Geotab
g carta Carta
g motionventures Motion Ventures
g acommerce aCommerce
a GoVenti Venti Technologies
a plaud Plaud
a coinhako Coinhako
a k-ID k-ID
a talos-trading Talos
a visier Visier
a Sierra Sierra
a bifrost Bifrost
a dexmate Dexmate
a yotta Yotta
a flagright.com Flagright
l shopback-2 ShopBack
l Coda Coda
l portcast Portcast
l patsnap PatSnap
l palantir Palantir
l merklescience Merkle Science
l nium Nium
l crypto Crypto.com
l outsight Outsight
g cloudflare Cloudflare
g tenableinc Tenable
g alphasense AlphaSense
g anthropic Anthropic
g metabittechnologyllc Metabit Technology
g braze Braze
g zscaler Zscaler
g togetherai Together AI
g guardsquare Guardsquare
g boku Boku
g arizeai Arize AI
g physicsx PhysicsX
g numerix Numerix
g nascompany Nas Company
g alpaca Alpaca
g assemblyai AssemblyAI
g ebanx EBANX
g tenstorrent Tenstorrent
g maybellquantum Maybell Quantum Industries
g adyen Adyen
g straitsx StraitsX
g xendit Xendit
g worldquant WorldQuant
g gsrmarkets GSR
g maverickderivatives Maverick Derivatives
g twilio Twilio
g grafanalabs Grafana Labs
g gitlab GitLab
g airtrunk AirTrunk
g affinidi Affinidi
a openai OpenAI
a artafinance Arta Finance
a Abnormal.ai Abnormal AI
a exa Exa
a PaveBank Pave Bank
a generalrobotics General Robotics
a mistral.ai Mistral AI
a roboflow Roboflow
a veeda-ai Veeda AI
a checkout.com Checkout.com
a elevenlabs ElevenLabs
a Deepgram Deepgram
a clickhouse ClickHouse
a notion Notion
a kong Kong
a zilliz Zilliz
a furiosa-ai FuriosaAI
a amplitude Amplitude
l ninjavan Ninja Van
l weride WeRide
l field-ai FieldAI
l gotogroup GoTo Group
l wintermute-trading Wintermute
l coinmarketcap CoinMarketCap
l sonarsource Sonar
l ion ION Group
l veeva Veeva Systems
l ciandt CI&T
l kpler Kpler
l saviynt Saviynt
"""
RESERVE = """
g nscaleoperationsukltd Nscale
g daylightsecurity Daylight Security
g telnyx54 Telnyx
g bvnk BVNK
g dynamitegames Dynamite Games
g nex Nex
g selinicapital Selini Capital
g nksecuritiesresearch NK Securities Research
g digitalbridge DigitalBridge
g tudorgroup Tudor Group
g firmus Firmus
g jumio Jumio
g axon Axon
g chainguard Chainguard
g forter Forter
g censys Censys
g sumologic Sumo Logic
g finitestate Finite State
g agilysys Agilysys
g elwoodtechnologies Elwood Technologies
g dragos Dragos
g ivalua Ivalua
a hud HUD
a vinci Vinci
a krew Krew
a bjakcareer BJAK
a lumilens Lumilens
a hightouch-inc Hightouch
a openrouter OpenRouter
a alchemy Alchemy
a quantexa Quantexa
a Linear Linear
a menlosecurity Menlo Security
a omni Omni
a coder Coder
a sitecore Sitecore
a temporal Temporal Technologies
a camunda Camunda
a sardine Sardine
a hoxhunt Hoxhunt
l funxyz fun.xyz
l unlimit Unlimit
l ogury Ogury
l revinate Revinate
l tribe-payments Tribe Payments
l analyticpartners Analytic Partners
l coupa Coupa
l odaseva Odaseva
l audinate Audinate
l sonatype Sonatype
"""

PLATFORMS = {"g": "greenhouse", "a": "ashby", "l": "lever"}
SG = re.compile(r"\b(singapore|sg)\b", re.I)
INTERN = re.compile(r"\b(intern|internship)\b", re.I)
EXTRA = re.compile(r"\b(ai|ml|it|qa|sre|devops|automation|robotics|data|cloud|engineering|"
                   r"security|systems?|semiconductor|fpga|quantitative|computer vision|"
                   r"full[- ]stack|machine learning|firmware)\b", re.I)


def parse(raw):
    entries = []
    for line in raw.strip().splitlines():
        kind, token, name = line.split(maxsplit=2)
        if not re.fullmatch(r"[a-zA-Z0-9._-]+", token):
            raise ValueError(f"Unexpected board token: {token}")
        entries.append((name, token, PLATFORMS[kind]))
    return entries


def key(row):
    return row[2].lower(), row[1].lower()


def clean(s):
    return " ".join(str(s).split())


def scan_one(board, keywords, get_postings, normalise):
    name, token, platform = board
    result = dict(name=name, token=token, platform=platform, listed=0, sg=0,
                  matches=[], review=[], state="failed")
    try:
        jobs = get_postings(platform, token)
        result["listed"] = len(jobs)
        seen = set()
        for raw in jobs:
            job = normalise(platform, raw)
            url = str(job["url"]).strip()
            parsed = urlsplit(url)
            if parsed.scheme not in ("http", "https") or not parsed.hostname:
                raise ValueError("Invalid job URL")
            uid = parsed.path.rstrip("/").split("/")[-1] if platform == "ashby" else raw.get("id")
            uid = str(uid).strip() if uid is not None else ""
            if not uid or uid in seen:
                raise ValueError("Missing or repeated job ID")
            seen.add(uid)
            if not SG.search(job["location"]):
                continue
            result["sg"] += 1
            title = clean(job["title"])
            if not INTERN.search(title + " " + job["employment"]):
                continue
            record = {"title": title, "url": url}
            if is_tech_title(title, keywords):
                result["matches"].append(record)
            elif EXTRA.search(title):
                result["review"].append(record)
        result["state"] = "eligible" if result["sg"] else ("no_sg" if jobs else "empty")
    except HTTPError as e:
        result["error"] = f"HTTP {e.code}"
    except Exception as e:
        result["error"] = f"{type(e).__name__}: {clean(e)[:120]}"
    return result


def scan_batch(boards, keywords, get_postings, normalise, blocked=()):
    # One worker per provider, sequential within a provider.
    def worker(platform):
        output = []
        paused = platform in blocked
        for board in boards:
            if board[2] != platform:
                continue
            if paused:
                row = dict(name=board[0], token=board[1], platform=platform,
                           state="skipped", error="provider rate limited", matches=[], review=[], sg=0)
            else:
                row = scan_one(board, keywords, get_postings, normalise)
                paused = row.get("error") == "HTTP 429"
                time.sleep(0.45)
            output.append(row)
            print(f"{row['state']:8} {board[0]} | SG={row['sg']} "
                  f"match={len(row['matches'])} review={len(row['review'])} "
                  f"{row.get('error', '')}", flush=True)
        return output
    with ThreadPoolExecutor(max_workers=3) as pool:
        return [entry for group in pool.map(worker, PLATFORMS.values()) for entry in group]


def company(r):
    return r["name"], r["token"], r["platform"]


def choose(results, existing, target):
    used = {key(row) for row in existing}
    names = {row[0].strip().casefold() for row in existing}
    need = max(0, target - len(names))
    ranked = sorted((r for r in results if r["state"] == "eligible"),
                    key=lambda r: (-len(r["matches"]), -len(r["review"]), -r["sg"], r["name"]))
    selected = []
    for record in ranked:
        if len(selected) >= need:
            break
        board = company(record)
        name = board[0].strip().casefold()
        if key(board) in used or name in names:
            continue
        used.add(key(board))
        names.add(name)
        selected.append(board)
    return selected


def read_companies(conn):
    return conn.execute("SELECT company_name, board_token, platform FROM public.companies").fetchall()


def seed_update(original, added):
    def quote(s):
        return "'" + s.replace("'", "''") + "'"
    new = []
    for row in added:
        if re.search(r"'"+re.escape(row[1])+r"'\s*,\s*'"+re.escape(row[2])+r"'", original.decode("utf-8-sig"), re.I):
            continue
        new.append("    (" + ", ".join(map(quote, row)) + ")")
    if not new:
        return original
    nl = "\r\n" if b"\r\n" in original else "\n"
    sql = ("\n-- TrynApply validated Singapore boards\n"
           "INSERT INTO companies (company_name, board_token, platform)\nVALUES\n"
           + ",\n".join(new) + "\nON CONFLICT (platform, board_token) DO NOTHING;\n")
    return original.rstrip(b"\r\n") + nl.encode() + sql.replace("\n", nl).encode()


def replace_bytes(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        f.write(data)
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def apply(get_connection, seed, original, results, target):
    changed = False
    backup = Path(tempfile.mkdtemp(prefix="TrynApply-91-")) / "seed.sql"
    backup.write_bytes(original)
    print("Seed backup:", backup)
    added = []
    try:
        with get_connection() as conn:
            with conn.transaction():
                if conn.execute("SELECT current_database()").fetchone()[0] != "trynapply":
                    raise RuntimeError("Unexpected target database.")
                conn.execute("SET LOCAL lock_timeout = '5s'")
                conn.execute("LOCK TABLE public.companies IN SHARE ROW EXCLUSIVE MODE")
                selected = choose(results, read_companies(conn), target)
                for board in selected:
                    inserted = conn.execute("""
                        INSERT INTO public.companies (company_name, board_token, platform)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (platform, board_token) DO NOTHING
                        RETURNING company_id
                    """, board).fetchone()
                    if inserted:
                        added.append(board)
                updated = seed_update(original, added)
                if seed.read_bytes() != original:
                    raise RuntimeError("seed.sql changed during scan. Please rerun.")
                if updated != original:
                    replace_bytes(seed, updated)
                    changed = True
    except BaseException:
        if changed and seed.read_bytes() == updated:
            replace_bytes(seed, original)
        raise
    return added


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="insert eligible employers and update seed.sql")
    parser.add_argument("--target", type=int, default=100, help="target total distinct company names (default 100)")
    args = parser.parse_args()
    if not 1 <= args.target <= 10000:
        parser.error("Choose a positive target up to 10000.")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    root = Path.cwd()
    seed = root / "seed.sql"
    if not all((root / f).is_file() for f in ["database.py", "fetch_jobs.py", "validate_companies.py", "seed.sql"]):
        parser.error("Run from the TrynApply project root.")
    sys.path.insert(0, str(root))
    from database import get_connection
    from fetch_jobs import TECH_KEYWORDS
    from validate_companies import get_postings, normalise
    primary, reserve = parse(PRIMARY), parse(RESERVE)
    all_boards = primary + reserve
    if (len(primary) != 100 or len(reserve) != 50 or len({key(b) for b in all_boards}) != 150
            or len({b[0].casefold() for b in all_boards}) != 150):
        parser.error("Unexpected or duplicate candidate rows.")
    original = seed.read_bytes()
    with get_connection() as conn:
        existing = read_companies(conn)
        db = conn.execute("SELECT current_database()").fetchone()[0]
        if args.apply and db != "trynapply":
            parser.error(f"Expected trynapply, found {db}. No changes made.")
    names = {row[0].strip().casefold() for row in existing}
    used = {key(row) for row in existing}
    print(f"Database {db} | current employers {len(names)} | target {args.target}")
    if len(names) >= args.target:
        print("Target already met. Nothing changed.")
        return
    keywords = [k.strip().lower() for k in TECH_KEYWORDS if k.strip()]
    def scan(batch, blocked=()):
        pending = [b for b in batch if key(b) not in used and b[0].casefold() not in names]
        print(f"Checking {len(pending)} candidate boards, skipping existing entries.")
        return scan_batch(pending, keywords, get_postings, normalise, blocked)
    results = scan(primary)
    if len(names) + len(choose(results, existing, args.target)) < args.target:
        print("Checking backup candidates for remaining places.")
        blocked = {r["platform"] for r in results if r.get("error") == "HTTP 429"}
        results.extend(scan(reserve, blocked))
    selected = choose(results, existing, args.target)
    report = Path(tempfile.mkdtemp(prefix="TrynApply-scan-")) / "boards.json"
    report.write_text(json.dumps(dict(target=args.target, selected=selected, results=results),
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    if args.apply and selected:
        added = apply(get_connection, seed, original, results, args.target)
    else:
        added = []
    with get_connection() as conn:
        final = read_companies(conn)
    total = len({row[0].strip().casefold() for row in final})
    print("\n--- STEP 91 SUMMARY ---")
    print("Mode:", "APPLY" if args.apply else "PREVIEW")
    for status in ["eligible", "no_sg", "empty", "failed", "skipped"]:
        print(status, sum(r["state"] == status for r in results))
    print("Eligible boards with internship matches:", sum(
        r["state"] == "eligible" and bool(r["matches"]) for r in results))
    print("Selected:", len(selected), "| Inserted:", len(added))
    print("Total companies:", total, "| Target:", args.target)
    print("Remaining to target:", max(0, args.target - total))
    print("Report:", report)
    if total < args.target and args.apply:
        print("Shortfall: no empty, failed or non-Singapore boards were added.")
    if not args.apply:
        print("Preview only. Use --apply to write changes.")


if __name__ == "__main__":
    main()
