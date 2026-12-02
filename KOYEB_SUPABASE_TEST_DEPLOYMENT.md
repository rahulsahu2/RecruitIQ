# RecruitIQ free testing deployment: Koyeb + Supabase

This guide prepares the existing RecruitIQ GitHub repository for a free shared testing environment. It does not replace a production backup, retention plan, or security review.

## What each service does

- **Koyeb** runs the FastAPI web application from the `main` branch.
- **Supabase** supplies the PostgreSQL database.
- RecruitIQ currently keeps uploaded files in its local `data/documents` folder. On Koyeb Free this disk is temporary. Treat attachments as disposable test data until object storage is configured.

## Create the Supabase test database

1. Create a new Supabase project intended only for RecruitIQ testing. Use a strong database password and save it privately.
2. In **Connect**, copy the **direct PostgreSQL connection string** (not the pooled URL) for SQLAlchemy. It must begin with `postgresql://` or `postgresql+psycopg://`.
3. Keep the project in a nearby region where practical. Do not put the connection string in GitHub or in source files.

Supabase Free currently includes a 500 MB database and 1 GB file storage, but its project can pause after a week of low database activity. Opening the app and making normal test requests keeps it active; a paused project can be resumed in the Supabase dashboard.

## Create the Koyeb web service

1. Sign in to Koyeb and choose **Create Web Service**.
2. Connect GitHub, then choose `dka90/RecruitIQ`, branch `main`.
3. Select the **Buildpack** builder. The repository's `requirements.txt`, `runtime.txt`, and `Procfile` provide the Python version and start command.
4. Select the **Free** instance in Frankfurt or Washington, D.C. and keep one instance.
5. Add these environment variables in Koyeb's secret/environment-variable screen:

   | Name | Value |
   | --- | --- |
   | `DATABASE_URL` | The private Supabase PostgreSQL connection string |
   | `SECRET_KEY` | A new random long secret; do not reuse a previous secret |
   | `HOST` | `0.0.0.0` |
   | `RECRUITIQ_MIGRATE_BUNDLED_SQLITE` | `true` only for the first empty test database; change to `false` after the first successful start |
   | `ALLOW_DEFAULT_ADMIN_LOGIN` | `true` only for initial test bootstrapping; change to `false` after creating/resetting the administrator account |
   | `RECRUITIQ_DISABLE_SCHEDULER` | `0` |
   | `COMPANY_NAME` | `RecruitIQ` |

6. Expose HTTP port `8000` (or let Koyeb route the port discovered from the `PORT` environment variable) and use `/health` as the health check path.
7. Deploy, open `/health`, then sign in and verify Candidates, Jobs, Candidate Tracker and one document test.

## First-start safety checks

- Start with a new empty Supabase database. The bundled SQLite migration is for sample/test data only.
- Do not set `RECRUITIQ_MIGRATE_BUNDLED_SQLITE=true` against a database already containing your required records.
- After the first healthy deployment, set that migration variable to `false` and redeploy once.
- Create/confirm a private administrator password. Do not keep shared default credentials.
- Export/download any data still accessible from the previous Render instance before treating this new environment as authoritative.

## Free-tier limitations

- Koyeb's free web service scales to zero after one hour without traffic. The first request after idle time can be slow.
- Koyeb free disk is not persistent, so currently uploaded resumes/contracts/documents can disappear after a redeploy or restart.
- Supabase Free currently provides 500 MB of database capacity and 1 GB of object storage, and can pause after a week of low activity.
- These limits are suitable for a small, disposable team test. They are not a production hosting or backup strategy.

## Next improvement: persistent uploads

Before storing real CVs or contracts, update RecruitIQ to store attachments in a private Supabase Storage bucket and keep only object keys in PostgreSQL. That change needs the Supabase project URL, an approved private bucket, and server-side credentials entered only in Koyeb's secrets screen.
