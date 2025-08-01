beginner-friendly guide for deploying your FastAPI backend using Alembic and PostgreSQL to Railway, and setting up CI/CD with GitHub Actions on Windows. This will include:

* Getting started with Railway (account, project setup, access roles)
* Creating and connecting a PostgreSQL database
* Setting environment variables properly
* Linking your GitHub repo to Railway
* Writing GitHub Actions to auto-deploy on staging branch push or PR merge
* Running Alembic migrations (`upgrade head`) as part of the deployment

I’ll format it clearly and walk through every step with simple explanations for each tool or concept.


# Railway Deployment Setup for Sylva Health Backend

This guide provides step-by-step instructions for deploying the Sylva Health FastAPI backend to Railway with automated GitHub Actions CI/CD.

## Prerequisites
- GitHub repository with your FastAPI code
- Railway account (free tier available)
- Basic understanding of environment variables

## 1. Railway Setup

1. **Create or join a Railway project.** Go to [railway.com](https://railway.com) and sign up (e.g. via GitHub or Google). If your team has invited you, click the invite link in your email and accept access. You’ll now have a Railway **project** workspace.
2. **Check your role.** In Railway each project has roles: **Owner** (full admin), **Editor** (can deploy, change settings and add secrets), and **Viewer** (read-only). Make sure you are an **Editor** or **Owner** (Viewers cannot deploy or see secrets).
3. **Create a new project.** In the Railway dashboard, click **New Project**. You can start from a blank project or select “Deploy from GitHub repo” if you already have a GitHub repo. (Railway will prompt you to link your GitHub account if it’s not already connected.)
4. **Add a PostgreSQL service.** In your new project, click **+** (or press ⌘/Ctrl+K) and choose **PostgreSQL** from the template list. Railway will provision a database container for you. After it’s created, Railway automatically provides environment variables for the database (such as `DATABASE_URL`, `PGHOST`, `PGUSER`, etc.) that your app can use.

   For example, Railway will set up `DATABASE_URL` (the full connection string) and separate `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, `PGDATABASE` variables for the Postgres service. You can reference these in your app’s config (or pass them as Railway service variables, as described below).

## 2. Environment Configuration

### Required Environment Variables for Railway

---

## 3. Getting Railway Tokens and Service IDs

### RAILWAY_TOKEN (Project Token)

The `RAILWAY_TOKEN` is required for GitHub Actions to authenticate with Railway and deploy your application.

**How to get your RAILWAY_TOKEN:**

1. **Navigate to your Railway project** - Go to [railway.com](https://railway.com) and open your project dashboard
2. **Access project settings** - Click on your project name, then go to **Settings**
3. **Create a project token** - Go to the **Tokens** tab and click **New Token**
4. **Configure the token:**
   - **Name**: Give it a descriptive name (e.g., "GitHub Actions Deploy")
   - **Environment**: Select the environment you want to deploy to (usually "production" or "staging")
   - **Permissions**: The token will have access to deploy and manage the selected environment
5. **Copy the token** - Railway will display the token once. **Copy it immediately** as you won't be able to see it again
6. **Add to GitHub Secrets** - In your GitHub repository, go to **Settings → Secrets and variables → Actions** and add a new secret named `RAILWAY_TOKEN` with the copied value

**Token Types:**
- **Project Token** (`RAILWAY_TOKEN`): Scoped to a specific project and environment. Use this for CI/CD deployments.
- **Account Token** (`RAILWAY_API_TOKEN`): Personal account access. Not recommended for CI/CD.

### SVC_ID (Service ID)

The `SVC_ID` is your service identifier within the Railway project, used to specify which service to deploy.

**How to get your SVC_ID:**

1. **Open your Railway project** - Go to your project dashboard
2. **Click on your service** - Click on the service tile you want to deploy (e.g., your FastAPI backend service)
3. **Copy the Service ID** - Use the keyboard shortcut:
   - **Mac**: `CMD + K` → "Copy Service ID"
   - **Windows/Linux**: `CTRL + K` → "Copy Service ID"
4. **Alternative method** - You can also find the Service ID in the URL when viewing your service:
   ```
   https://railway.app/project/[PROJECT_ID]/service/[SERVICE_ID]
   ```
   The `SERVICE_ID` part is your `SVC_ID`

**Using in GitHub Actions:**
```yaml
env:
  RAILWAY_TOKEN: ${{ secrets.RAILWAY_TOKEN }}
  SVC_ID: your-service-id-here  # Replace with actual service ID

steps:
  - name: Deploy to Railway
    run: railway up --service=${{ env.SVC_ID }}
```

**Important Notes:**
- Keep your `RAILWAY_TOKEN` secure and never commit it to your repository
- The `SVC_ID` is not sensitive and can be included directly in your workflow files
- Project tokens are environment-specific, so create separate tokens for staging and production if needed
- If you recreate your service, you'll need to update the `SVC_ID`

---

## 3. GitHub Actions Setup

You need to set these environment variables in Railway's **Variables** tab. Here's what to replace from your local `.env`:

**🔄 REPLACE THESE (Railway-specific):**
```bash
# Database - Railway will provide this automatically
DATABASE_URL=${{ Postgres.DATABASE_URL }}  # Use Railway's Postgres reference

# Environment
ENVIRONMENT=staging  # Change from 'development' to 'staging'
DEBUG=False          # Change from True to False for production

# Frontend URL - Update to your actual frontend domain
FRONTEND_URL=https://your-frontend-domain.com  # Replace localhost:3000
```

**✅ KEEP THESE (Copy from your .env):**
```bash
# API Configuration
API_TITLE=Sylva Health Oliver Backend
API_DESCRIPTION=Healthcare backend API for clinical trial matching and patient management
API_VERSION=1.0.0

# Security (CRITICAL - Use strong production values)
SECRET_KEY=your_32_char_strong_secret_key_here  # Generate a new strong key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080
REFRESH_TOKEN_EXPIRE_DAYS=7

# User Verification
USER_VERIFICATION_CHECK=False
USER_VERIFICATION_EXPIRE_MINUTES=10800

# Email/SMTP Configuration
SMTP_PORT=587
SMTP_HOST=smtp.example.com
SMTP_USER=user@example.com
SMTP_PASSWORD=your_smtp_password
EMAILS_FROM_EMAIL=noreply@example.com
EMAILS_FROM_NAME=Sylva Health

# Dropbox Sign API
DROPBOX_SIGN_API_KEY=your_api_key_here
DROPBOX_SIGN_CLIENT_ID=your_client_id_here
DROPBOX_SIGN_WEBHOOK_SECRET=your_webhook_secret_here
DROPBOX_SIGN_TEST_MODE=True  # Set to False for production
DROPBOX_SIGN_BASE_URL=https://api.hellosign.com/v3

# Encryption & Security
PHI_ENCRYPTION_KEY=your_encryption_key_here  # Keep your existing key
PATIENT_HASH_SALT=your_secure_random_salt_here
EMAIL_SALT=sylva_health_email_salt_2025

# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4.1-nano-2025-04-14
```

**❌ REMOVE THESE (Docker Compose only):**
```bash
# These are only for local Docker Compose - don't add to Railway
POSTGRES_USER=postgres
POSTGRES_PASSWORD=admin
POSTGRES_DB_NAME=sylvahealth_db
PGADMIN_DEFAULT_EMAIL=admin@example.com
PGADMIN_DEFAULT_PASSWORD=admin
```

### Setting Variables in Railway

1. **Go to your Railway service** → **Variables** tab
2. **Use Raw Editor** to paste all the variables at once, or
3. **Add individually** using "New Variable" button
4. **Database URL**: Use `${{ Postgres.DATABASE_URL }}` to reference Railway's Postgres service

1. **Set app secrets and configs.** In Railway, click on your FastAPI service (the one created by “Deploy from GitHub” or that you’ll push code into), then go to the **Variables** tab. Here you can add any required environment variables for your app. For example, you might add `SECRET_KEY` or other API keys. Click **New Variable** and enter the name and value, or use the **Raw Editor** to paste an entire `.env` file. These values are encrypted and deployed with your service. (Only Editors/Owners can see or change them – Viewers cannot.)
2. **Configure the database URL.** If your FastAPI code expects a `DATABASE_URL` environment variable, you can use the one Railway provided. For instance, set a variable `DATABASE_URL` equal to the value of Railway’s `DATABASE_URL` (shown on the Postgres service page). Alternatively, in the Variables tab of your app service you can add a *reference* to the Postgres service’s URL (e.g. `DATABASE_URL=${{ Postgres.DATABASE_URL }}`) so that your app always uses the Railway Postgres database. (If you use a different database, copy its connection string into a Railway variable here.)
3. **Create a project token for CI/CD.** To let GitHub Actions interact with Railway, generate a **project token**. In your Railway project, go to **Settings → Tokens** and click **New Token**. This will produce a long token string (save it somewhere secure; it’s hidden after you leave the page). This token will allow the Railway CLI in CI to deploy and access environment variables.

   &#x20;*Railway UI: Creating a project token (in **Settings → Tokens**) for use in GitHub Actions.*
   After creating the token, you will add it as a secret in GitHub (next section).

## 3. Link GitHub to Railway

1. **Connect your GitHub repo.** In Railway, open your project and click **Deploy from GitHub repo** (or the **Connect Repository** button). Select your FastAPI repository from the list. If you haven’t linked accounts yet, Railway will ask you to authorize GitHub access. Once linked, click **Deploy Now**. This tells Railway to clone your repo and start a build/deployment.
2. **Choose the branch for auto-deploy.** By default, Railway will auto-deploy when you push to the branch you just connected (often `main`). If you want to use a separate `staging` branch, create a new **Environment** in Railway: click the dropdown next to your environment name (top of the project page) and choose **New Environment**. Name it “staging” and configure it to auto-deploy from the `staging` branch. Now pushes or pull requests to `staging` will trigger that staging deployment automatically.

## 4. CI/CD with GitHub Actions

1. **Add secrets to GitHub.** In your GitHub repo, go to **Settings → Secrets → Actions** and click **New repository secret**. Add a secret named `RAILWAY_TOKEN` and paste the project token you generated in Railway. (Optionally add a secret `SVC_ID` with your Railway service ID, or you can just put the service ID directly in the workflow.) Your Railway service ID is shown on the Railway dashboard (in the service’s settings or URL).

   &#x20;*GitHub repository Settings > Secrets: add `RAILWAY_TOKEN` (and optionally `SVC_ID`) so Actions can deploy.*
   With `RAILWAY_TOKEN` in place, your workflow can authenticate to Railway.

2. **Create the GitHub Actions workflow.** In your repository, create a file `.github/workflows/deploy.yml`. This YAML will run on pushes/PRs to the `staging` branch and use the Railway CLI to deploy. For example:

   ```yaml
   name: Deploy to Railway

   on:
     push:
       branches: [staging]
     pull_request:
       branches: [staging]

   jobs:
     deploy:
       runs-on: ubuntu-latest
       container: ghcr.io/railwayapp/cli:latest
       env:
         # Replace with your actual service ID (or set SVC_ID as a secret)
         SVC_ID: my-service-id
         RAILWAY_TOKEN: ${{ secrets.RAILWAY_TOKEN }}
       steps:
         - uses: actions/checkout@v3
         - name: Deploy with Railway CLI
           run: railway up --service=${{ env.SVC_ID }}
         - name: Run Alembic migrations
           run: railway run alembic upgrade head --service=${{ env.SVC_ID }}
   ```

   This workflow uses the official Railway CLI container (no need to install the CLI yourself). It checks out your code, then runs `railway up` to build and deploy the app to your Railway service. Finally it runs `railway run alembic upgrade head` to apply any new database migrations on the Railway Postgres service. (Because we set `RAILWAY_TOKEN`, the CLI is authenticated; `SVC_ID` tells it which service to update.)

3. **Push changes to trigger deployment.** Commit and push `deploy.yml` (and any code changes) to your repository. Now, whenever you push to or open a PR against the `staging` branch, GitHub Actions will run this workflow. If everything succeeds, your FastAPI app will be built and deployed on Railway, and the database schema will be updated.

## 5. Using Alembic for Migrations

Alembic manages your database schema over time. It reads your SQLAlchemy models and generates migration scripts. In short, Alembic treats migrations like version control for your database. Here’s the typical workflow:

* **Initialize Alembic (once).** In your project (if not done already), run:

  ```bash
  alembic init alembic
  ```

  This creates an `alembic/` folder with configuration and a `versions/` subfolder.

* **Generate a new migration.** After changing your SQLAlchemy models (e.g. adding a table or column), run:

  ```bash
  alembic revision --autogenerate -m "Describe change here"
  ```

  This tells Alembic to compare the models to the current database schema and create a new migration script for any changes. For example, if you added a `User` model, you might run:

  ```bash
  alembic revision --autogenerate -m "create users table"
  ```

  This step is shown in many guides.

* **Apply migrations to the database.** To update the database schema to the latest state, run:

  ```bash
  alembic upgrade head
  ```

  This applies all pending migrations (up to the head). You should run this after each deployment so your Railway Postgres reflects the current models. In our CI workflow above, we do this automatically with `railway run alembic upgrade head`.

In summary, whenever you change models: generate an Alembic revision, then upgrade. The examples above show the basic commands. Keep your `alembic.ini` or `env.py` configured to use your `DATABASE_URL` (for example, loading it from environment), so Alembic knows which database to update.

**TL;DR:** Use Alembic to version your schema and run `alembic upgrade head` on each deploy so your Railway database stays in sync.

By following these steps, your FastAPI app (with Alembic migrations) will build and deploy automatically on Railway whenever you push to the designated branch, with the database schema properly initialized or updated.

**References:** Official Railway docs and blogs; Alembic usage guides.
