# Deploying TrynApply

The production server mounts the existing FastAPI app under `/api` and serves the compiled dashboard at `/`. Local development still uses Uvicorn and the Vite proxy. Jobmaxxing stores profiles on each device. A new domain starts with an empty browser profile.

## Database and collection

1. In [Neon](https://console.neon.tech), create a separate free PostgreSQL project in AWS Singapore. Use its empty database. Under **Connect**, switch connection pooling off and copy the direct PostgreSQL URL. Keep its TLS options.
2. Save that URL as the [GitHub Actions repository secret](https://github.com/anand355/tryapply/settings/secrets/actions/new) named `TRYNAPPLY_DATABASE_URL`. Never publish it in a file, terminal transcript or chat.
3. In [Refresh internships](https://github.com/anand355/tryapply/actions/workflows/internships.yml), choose **Run workflow** on main and check **Initialise** once. The script loads schema.sql and seed.sql in one transaction only for an empty database. It never copies rows from your local database. The collector then reads the employer boards.
4. Confirm a successful workflow and check the summary for failed companies and matched listings. The schedule targets 07:17 Singapore time daily. GitHub can delay scheduled jobs. To refresh manually, run the workflow with Initialise unchecked.

## Website

1. [Import the GitHub repository on Vercel](https://vercel.com/new). Use the personal Hobby plan for a non-commercial project. Keep the root at the repository root, the framework FastAPI and the output directory at its default. The build command is in vercel.json. Choose Node 24 for the frontend build.
2. In Neon use the same branch and database and switch pooling on. For the web app, prefer a separate database login with only CONNECT, schema USAGE and SELECT on the required tables and views. Save the pooled URL on Vercel as `TRYNAPPLY_DATABASE_URL` in Production only. Do not prefix this server variable with VITE_. Preview deployments have no database unless you supply their own isolated credentials.
3. Deploy. Future pushes to main can update the linked production deployment. Do not share the link until the checks below pass.

## Verify the release

Open the production URL in a private window. Check that internships appear, filtering works and the Jobmaxxing page opens. Replace the example hostname before running the following in PowerShell.

```powershell
$site = "https://your-project.vercel.app"
Invoke-RestMethod "$site/api/health"
Invoke-RestMethod "$site/api/jobs?limit=1"
Invoke-RestMethod "$site/api/pipeline/runs?limit=1"
```

The health response should show a connected database. If the list is empty, check the latest pipeline summary and confirm both environments use the same database. For a 503, check the Production variable, SSL settings and Neon access, then redeploy. If a deployment fails, keep the last working deployment active. Disable the scheduled workflow in Actions if you want to stop collection.
