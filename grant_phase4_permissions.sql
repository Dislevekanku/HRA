-- Grant Permissions for Phase 4 Tables (Sessions & Memories)
-- Run this AFTER creating the sessions and memories tables
-- This grants the necessary permissions to Supabase roles

-- Grant usage on schema (if not already done)
GRANT USAGE ON SCHEMA "OncoTrials" TO anon, authenticated, service_role;

-- Grant permissions on Phase 4 tables
GRANT ALL ON "OncoTrials".sessions TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".memories TO anon, authenticated, service_role;

-- Grant usage on sequences (for auto-generated UUIDs)
GRANT USAGE ON ALL SEQUENCES IN SCHEMA "OncoTrials" TO anon, authenticated, service_role;

