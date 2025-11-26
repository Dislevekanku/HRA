-- Grant Permissions for OncoTrials Schema
-- Run this AFTER creating the schema and tables if you get permission errors
-- This grants the necessary permissions to Supabase roles

-- Grant usage on schema
GRANT USAGE ON SCHEMA "OncoTrials" TO anon, authenticated, service_role;

-- Grant permissions on all tables
GRANT ALL ON "OncoTrials".research_questions TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".papers TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".question_papers TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".session_logs TO anon, authenticated, service_role;

-- Grant usage on sequences (for auto-generated UUIDs)
GRANT USAGE ON ALL SEQUENCES IN SCHEMA "OncoTrials" TO anon, authenticated, service_role;

