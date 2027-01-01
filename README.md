# TrynApply

Find technology internships in Singapore, compare the skills listed for each role with your resume, and build a preparation plan for the roles you want.

[Internships](#internships) · [Jobmaxxing](#jobmaxxing) · [Local setup](#local-setup) · [API](#api) · [Testing](#testing)

## Internships

TrynApply brings together listings from Greenhouse, Lever and Ashby. Search by title or company, select multiple employers, and match **any** or **all** of the selected skills. Open a listing to read its description, save it for later, or follow the original application link when available.

The skills chart shows how often each skill appears among active listings with at least one detected skill. A listing can count towards several skills, so the percentages can add up to more than 100%.

## Jobmaxxing

Choose **Upload resume** or **Paste resume**, review the detected skills and save your profile. Pick **Prepare for this role** on a listing to open its four-stage plan.

| Stage | What you can do |
| --- | --- |
| Assess fit | Compare your confirmed skills with the role’s tags and check the original requirements. |
| Learn skills | Prioritise gaps and organise exercises around your weekly study time. |
| Build a project | Practise a relevant task, test edge cases and prepare a short demo. |
| Practise interviews | Rehearse role-specific questions and review prompts for each answer. |

**How matching works.** A role lists Python, SQL and Linux. If you confirm Python and SQL, your coverage is **67%** and Linux appears on your roadmap. Each distinct tag has equal weight. A role with no tags has no score. Review dates, qualifications and experience requirements separately.

**Resume handling.** The browser reads text-based PDFs, Word documents (`.docx`), plain text files and pasted text. Files can be up to 5 MB and PDFs up to 10 pages. A rule-based check screens out common cover letters, job ads and course handouts. Unusual layouts can be misclassified. For scanned documents, paste the extracted text.

**Privacy.** Resume contents are processed in your browser. Confirmed skills, weekly study hours, progress and saved listings use local browser storage. Interview drafts stay in memory while you work on a role. Clearing site data removes your saved information. A hosted site and localhost have separate storage.

## How it works

```mermaid
flowchart LR
  Boards["Greenhouse · Lever · Ashby"] --> Collector["Python collectors"]
  Collector --> Filter["Filter listings and extract skills"]
  Filter --> DB[(PostgreSQL)]
  DB --> API[FastAPI]
  API --> UI["React + TypeScript"]
  Resume["Resume on your device"] --> Match["Browser skill matching"]
  UI --> Match
  Match --> Plan["Jobmaxxing plan"]
```

The collector processes each employer separately and retries temporary request failures. A failed board fetch skips the missing-listing check for that employer. The API reads the stored listings so opening the dashboard does not trigger a fresh collection.

## Local setup

The commands below use Windows PowerShell. The development environment uses Python 3.14, Node.js 24, npm and PostgreSQL 19. Make sure `psql` and `createdb` are on your PATH.

### 1. Install dependencies

```powershell
git clone https://github.com/anand355/tryapply.git
Set-Location tryapply
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
```

### 2. Initialise a fresh local database

Run the following commands once against a new database. Skip this section if you already have a populated development database.

```powershell
createdb -h localhost -U postgres trynapply
psql -h localhost -U postgres -d trynapply -v ON_ERROR_STOP=1 -f schema.sql
psql -h localhost -U postgres -d trynapply -v ON_ERROR_STOP=1 -f seed.sql
```

Configure the connection used by [database.py](database.py) for the same database. Database settings referenced by the code include `DB_HOST`, `DB_NAME`, `DB_PASSWORD`, `DB_PORT`, `DB_USER`. For a new checkout, copy `.env.example` to `.env` and fill in your local values. Keep passwords and local configuration out of Git.

### 3. Collect listings and start the API

From the repository root, run the collector for the initial import. Run it again when you want to refresh the stored listings.

```powershell
.\.venv\Scripts\python.exe fetch_jobs.py
.\.venv\Scripts\python.exe -m uvicorn api:app --reload --host 127.0.0.1 --port 8000
```

Check [API health](http://127.0.0.1:8000/health) and [interactive API documentation](http://127.0.0.1:8000/docs).

### 4. Start the frontend

In a second terminal at the repository root, run

```powershell
npm.cmd --prefix frontend run dev
```

Open [TrynApply](http://localhost:5173) or the URL printed by Vite. In development, the frontend sends requests through `/api` to FastAPI.

## API

All routes below use GET and are relative to `http://127.0.0.1:8000`.

| Route | Returns |
| --- | --- |
| `/health` | API and database connectivity |
| `/jobs` | Listings with search, filters, sorting and pagination |
| `/jobs/{job_id}` | One listing and its skills |
| `/jobs/{job_id}/details` | Posting details and description when available |
| `/companies` | Employers and active listing counts |
| `/skills` | Available skill filters |
| `/analytics/skills` | Skill counts and percentages |
| `/pipeline/runs` | Collection history and run status |

For example, the following query finds up to ten listings tagged with both Python and SQL.

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/jobs?skill=Python&skill=SQL&skill_mode=all&limit=10"
```

## Testing

Run from the repository root.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --test frontend/tests/skillPlan.test.mjs frontend/tests/jobPrep.test.mjs frontend/tests/resumeCheck.test.mjs
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend run build
```

For a browser check, upload a resume, confirm your skills and tick a roadmap task. Refresh the page, then try a lab handout. A rejected scan should leave your profile and completed task unchanged.
