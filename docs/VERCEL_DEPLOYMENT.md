# AllerGuard — Vercel Production Deployment Guide

This document outlines the complete, production-grade deployment architecture for AllerGuard on **Vercel** backed by a persistent **Managed PostgreSQL** database.

---

## 1. Vercel Architecture Overview

AllerGuard uses Vercel's official Python Serverless runtime (`@vercel/python`):

```
                        ┌──────────────────────────────┐
                        │   Vercel Global Edge Network │
                        │      SSL Termination & CDN   │
                        └──────────────┬───────────────┘
                                       │
                         Rewrite /.* -> /api/index.py
                                       │
                        ┌──────────────▼───────────────┐
                        │  Vercel Python Lambda (WSGI) │
                        │  api/index.py -> create_app()│
                        └──────────────┬───────────────┘
                                       │
                  ┌────────────────────┴────────────────────┐
                  │                                         │
        ┌─────────▼─────────┐                     ┌─────────▼─────────┐
        │  /tmp File Cache  │                     │ Managed PostgreSQL│
        │  (Ephemeral OCR)  │                     │  (Neon/Supabase)  │
        └───────────────────┘                     └───────────────────┘
```

### Serverless Adaptations Applied:
1. **Entrypoint:** Exposed via [api/index.py](file:///E:/allerguard/api/index.py) exporting the WSGI `app` object.
2. **Routing:** Configured in [vercel.json](file:///E:/allerguard/vercel.json) using root rewrites to `api/index.py`.
3. **Storage:** Read-only root filesystem compliance by routing ephemeral image uploads to `/tmp/uploads` when `VERCEL=1`.
4. **Driver Support:** Configured for both `psycopg` (v3) and `psycopg2-binary` to support connection pooling.
5. **Headless Imaging:** Replaced heavy GUI OpenCV with `opencv-python-headless` and Pillow for optimized serverless bundle sizes.

---

## 2. Step 1: Provision Managed PostgreSQL Database

Serverless functions are stateless and cannot use local SQLite. A persistent PostgreSQL database is required.

### Recommended Provider: Neon Serverless Postgres (Official Vercel Partner)
1. Go to [https://neon.tech](https://neon.tech) and sign up (Free tier includes 0.5 GB storage and generous compute).
2. Click **Create Project**, name it `allerguard-prod`, and select your preferred region (e.g., US East / AWS).
3. Copy the provided connection string. It will look like:
   ```
   postgresql://allerguard_user:your_password@ep-cool-xyz.us-east-2.aws.neon.tech/allerguard_prod?sslmode=require
   ```

*(Alternative: You can also use [Supabase](https://supabase.com) or [Aiven](https://aiven.io). Any standard PostgreSQL database works.)*

---

## 3. Step 2: Initialize & Seed the Remote Database

Before deploying to Vercel, run the migration script from your local terminal to create all 10 tables and seed the knowledge base:

```powershell
cd E:\allerguard
python scripts/migrate_remote_db.py "YOUR_POSTGRES_CONNECTION_STRING"
```

This creates:
- `users`, `user_profiles`
- `allergy_categories` (Food, Skin, Medication, Environmental, Custom)
- `allergens` & `allergen_aliases` (FDA Big 9, INCI cosmetics, drug families, etc.)
- `user_allergies`, `screenings`, `screening_matches`, `journal_entries`, `environmental_logs`

---

## 4. Step 3: Deploy to Vercel via GitHub Integration

### If Your Repository is Private:
1. Go to [https://vercel.com/new](https://vercel.com/new).
2. If prompted, link your GitHub account `kratikachauhan1`.
3. If the repository does not appear in the list, click **"Adjust GitHub App Permissions"** and select repository `kratikachauhan1/AllerGuard`.
4. Click **Import** next to `AllerGuard`.

### Configure Environment Variables in Vercel:
Under the **Environment Variables** section before clicking Deploy, add:

| Variable Name | Value | Purpose |
|---|---|---|
| `FLASK_ENV` | `production` | Enables production security mode |
| `SECRET_KEY` | *(Generate a 32+ character random string)* | Used for session & CSRF signing |
| `DATABASE_URL` | `postgresql://...` *(from Step 1)* | Persistent PostgreSQL connection |
| `WTF_CSRF_ENABLED` | `True` | Form CSRF token verification |

*(Optional tip to generate a secret key in PowerShell: `python -c "import secrets; print(secrets.token_hex(32))"`)*

### Deploy:
Click **Deploy**. Vercel will:
- Clone `kratikachauhan1/AllerGuard` from GitHub.
- Install packages from `requirements.txt`.
- Build the serverless function `api/index.py`.
- Assign a production URL (e.g., `https://aller-guard-xyz.vercel.app`).

---

## 5. Live Production Verification Checklist

Once deployed, verify the following live endpoints:
- **Health Check:** `https://your-domain.vercel.app/healthz` &rarr; should return `{"status": "healthy", "database": "connected"}`.
- **Landing Page:** `https://your-domain.vercel.app/` &rarr; loads healthcare UI.
- **Guest Screening:** Visit `/screen/food` without logging in, paste an ingredient list (e.g. `peanuts, whey, salt`), and confirm results display.
- **Account Registration:** Register a new user at `/auth/register`.
- **Persistent Profile:** Add an allergy at `/profile/add` and verify it persists across refreshes.
- **Screening History:** Run an authenticated screening and verify it appears in `/history/`.
