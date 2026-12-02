# RecruitIQ — Render Free Test Deployment

This package is prepared for a temporary cloud test on Render.

## What it does
- Runs RecruitIQ as a FastAPI web service.
- Uses Render PostgreSQL instead of local SQLite.
- On first startup, when `RECRUITIQ_MIGRATE_BUNDLED_SQLITE=true` and the PostgreSQL database is empty, the bundled `data/recruitiq.db` demo data is copied into PostgreSQL.
- After the first successful migration, later restarts do not overwrite the cloud database.

## Deploy
1. Create a Render account.
2. Create a private GitHub repository named `RecruitIQ`.
3. Upload this package to the repository. Do not upload `.env` or any real secrets.
4. In Render choose **New > Blueprint** and connect the GitHub repository.
5. Render will read `render.yaml` and create:
   - `recruitiq-test` web service
   - `recruitiq-db` free PostgreSQL database
6. Wait for the first deploy to finish.
7. Open the generated `onrender.com` URL.
8. Login with `admin / admin` for the test environment.

## Important free-tier limits
Render Free web services can sleep after inactivity. Free Render Postgres is limited to 1 GB and expires after 30 days. This is for testing only, not production.

## Production later
Move the same application to a paid Render/VPS PostgreSQL setup, disable bundled SQLite migration, use a strong secret, and put documents in persistent/object storage.
