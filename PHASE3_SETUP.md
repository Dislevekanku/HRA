# Phase 3 Setup Guide

This guide will help you set up Supabase integration for the healthcare research agent.

## Prerequisites

1. A Supabase account (sign up at https://supabase.com)
2. Python environment with dependencies installed

## Step 1: Create Supabase Project

1. Go to https://supabase.com/dashboard
2. Click "New Project"
3. Fill in:
   - Project name: `clinical-evidence-navigator` (or your choice)
   - Database password: (save this securely)
   - Region: Choose closest to you
4. Wait for project to be created (2-3 minutes)

## Step 2: Get Your Supabase Credentials

1. In your Supabase project dashboard, go to **Settings** → **API**
2. Copy the following:
   - **Project URL** (this is your `SUPABASE_URL`)
   - **anon public** key (this is your `SUPABASE_ANON_KEY`)
   - **service_role** key (this is your `SUPABASE_SERVICE_ROLE_KEY`) - keep this secret!

## Step 3: Create Database Schema and Tables

1. In Supabase dashboard, go to **SQL Editor**
2. Open the file `supabase_schema.sql` from this project
3. Copy and paste the entire SQL into the SQL Editor
4. Click **Run** to execute
5. Verify schema and tables were created:
   - Go to **Database** → **Schemas** - you should see `OncoTrials` schema
   - Expand `OncoTrials` schema to see these tables:
     - `research_questions`
     - `papers`
     - `question_papers`
     - `session_logs`

## Step 3.5: Expose OncoTrials Schema (CRITICAL STEP)

**You must complete this step for the integration to work!**

1. In Supabase dashboard, go to **Settings** → **API**
2. Scroll down to find the **"Exposed schemas"** section
3. You'll see a list with `public` and `graphql_public` by default
4. Click **"Add schema"** or the **+** button
5. Type `OncoTrials` (case-sensitive, exactly as shown)
6. Click **Save** or press Enter
7. Wait a few seconds for the changes to take effect

**Why this is needed**: Supabase's PostgREST API only exposes schemas that are explicitly listed. Without this step, you'll get an error: "The schema must be one of the following: public, graphql_public"

**Note**: All tables are created in the `OncoTrials` schema (not the default `public` schema).

## Step 4: Configure Environment Variables

1. Copy `.env.example` to `.env` (if it doesn't exist, create it)
2. Fill in your Supabase credentials:

```env
SUPABASE_URL="https://xxxx.supabase.co"
SUPABASE_ANON_KEY="your_anon_key_here"
SUPABASE_SERVICE_ROLE_KEY="your_service_role_key_here"
GEMINI_API_KEY="your_gemini_api_key_here"
```

**Important**: Never commit `.env` to version control! It's already in `.gitignore`.

## Step 5: Install Dependencies

```powershell
pip install -r requirements.txt
```

This will install:
- `supabase` - Supabase Python client
- `python-dotenv` - For loading .env files
- `requests` - For HTTP requests (PubMed API)

## Step 6: Test the Setup

Run the test pipeline:

```powershell
python test_pipeline.py
```

If Supabase is configured correctly, you should see:
- Questions being saved to the database
- Papers being linked to questions
- Session logs being created

If you see warnings about Supabase, check:
1. Your `.env` file has correct credentials
2. Tables were created successfully
3. Your Supabase project is active

## Optional: Disable Database Saving

If you want to test without Supabase, you can run:

```python
result = run_full_pipeline(
    raw_query="Your question here",
    save_to_db=False
)
```

## Next Steps

- **Phase 3 Complete**: All tools are integrated
- **Future**: Implement real PubMed API calls in `tools/pubmed_tools.py`
- **Future**: Add more sophisticated search and filtering

## Troubleshooting

### "Supabase credentials not found"
- Check that `.env` file exists and has correct variable names
- Ensure no extra spaces in the `.env` file

### "Table does not exist"
- Run the SQL schema again in Supabase SQL Editor
- Check table names match exactly (case-sensitive)

### "Permission denied"
- Ensure you're using the correct key (ANON_KEY for client-side, SERVICE_ROLE_KEY for server-side)
- Check Row Level Security (RLS) policies in Supabase if enabled

