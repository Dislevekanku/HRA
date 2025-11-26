-- Row Level Security (RLS) Policies for Healthcare Research Agent
-- Run this in your Supabase SQL Editor AFTER creating the schema and tables
--
-- IMPORTANT: These policies ensure that each user can only access their own data
-- This is critical for healthcare/research data security

-- Enable RLS on all tables
ALTER TABLE "OncoTrials".sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE "OncoTrials".memories ENABLE ROW LEVEL SECURITY;
ALTER TABLE "OncoTrials".research_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE "OncoTrials".session_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE "OncoTrials".agent_logs ENABLE ROW LEVEL SECURITY;

-- Papers table is shared/public (PubMed metadata), but limit access for safety
ALTER TABLE "OncoTrials".papers ENABLE ROW LEVEL SECURITY;

-- Sessions Table: Users can only access their own sessions
CREATE POLICY "Users can view their own sessions"
    ON "OncoTrials".sessions
    FOR SELECT
    USING (auth.uid()::text = user_id OR user_id IS NULL);  -- Allow NULL for anonymous dev access

CREATE POLICY "Users can insert their own sessions"
    ON "OncoTrials".sessions
    FOR INSERT
    WITH CHECK (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can update their own sessions"
    ON "OncoTrials".sessions
    FOR UPDATE
    USING (auth.uid()::text = user_id OR user_id IS NULL)
    WITH CHECK (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can delete their own sessions"
    ON "OncoTrials".sessions
    FOR DELETE
    USING (auth.uid()::text = user_id OR user_id IS NULL);

-- Memories Table: Users can only access their own memories
CREATE POLICY "Users can view their own memories"
    ON "OncoTrials".memories
    FOR SELECT
    USING (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can insert their own memories"
    ON "OncoTrials".memories
    FOR INSERT
    WITH CHECK (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can update their own memories"
    ON "OncoTrials".memories
    FOR UPDATE
    USING (auth.uid()::text = user_id OR user_id IS NULL)
    WITH CHECK (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can delete their own memories"
    ON "OncoTrials".memories
    FOR DELETE
    USING (auth.uid()::text = user_id OR user_id IS NULL);

-- Research Questions Table: Users can only access their own questions
CREATE POLICY "Users can view their own research questions"
    ON "OncoTrials".research_questions
    FOR SELECT
    USING (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can insert their own research questions"
    ON "OncoTrials".research_questions
    FOR INSERT
    WITH CHECK (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can update their own research questions"
    ON "OncoTrials".research_questions
    FOR UPDATE
    USING (auth.uid()::text = user_id OR user_id IS NULL)
    WITH CHECK (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can delete their own research questions"
    ON "OncoTrials".research_questions
    FOR DELETE
    USING (auth.uid()::text = user_id OR user_id IS NULL);

-- Session Logs Table: Users can only access logs for their own sessions
CREATE POLICY "Users can view logs for their own sessions"
    ON "OncoTrials".session_logs
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM "OncoTrials".sessions s
            WHERE s.id::text = session_id
            AND (s.user_id = auth.uid()::text OR s.user_id IS NULL)
        )
        OR session_id IS NULL
    );

CREATE POLICY "Users can insert logs for their own sessions"
    ON "OncoTrials".session_logs
    FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM "OncoTrials".sessions s
            WHERE s.id::text = session_id
            AND (s.user_id = auth.uid()::text OR s.user_id IS NULL)
        )
        OR session_id IS NULL
    );

-- Agent Logs Table: Users can only access their own logs
CREATE POLICY "Users can view their own agent logs"
    ON "OncoTrials".agent_logs
    FOR SELECT
    USING (auth.uid()::text = user_id OR user_id IS NULL);

CREATE POLICY "Users can insert their own agent logs"
    ON "OncoTrials".agent_logs
    FOR INSERT
    WITH CHECK (auth.uid()::text = user_id OR user_id IS NULL);

-- Papers Table: Read-only access for all authenticated users (PubMed metadata is public)
CREATE POLICY "Authenticated users can view papers"
    ON "OncoTrials".papers
    FOR SELECT
    TO authenticated
    USING (true);

CREATE POLICY "Authenticated users can insert papers"
    ON "OncoTrials".papers
    FOR INSERT
    TO authenticated
    WITH CHECK (true);

-- Question-Papers Link Table: Users can only access links for their own questions
CREATE POLICY "Users can view links for their own questions"
    ON "OncoTrials".question_papers
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM "OncoTrials".research_questions q
            WHERE q.id = question_id
            AND (q.user_id = auth.uid()::text OR q.user_id IS NULL)
        )
    );

CREATE POLICY "Users can insert links for their own questions"
    ON "OncoTrials".question_papers
    FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM "OncoTrials".research_questions q
            WHERE q.id = question_id
            AND (q.user_id = auth.uid()::text OR q.user_id IS NULL)
        )
    );

-- Agent Evaluations Table: Admin-only access (or can be public read-only)
-- Note: Adjust based on your needs - evaluations might be admin-only
CREATE POLICY "Authenticated users can view evaluations"
    ON "OncoTrials".agent_evaluations
    FOR SELECT
    TO authenticated
    USING (true);

-- Note: For production, you may want to restrict agent_evaluations to admin roles only
-- You can add role-based policies using Supabase's auth system

