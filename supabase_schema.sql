-- Supabase Schema for Healthcare Research Agent
-- Run this in your Supabase SQL Editor to create the schema and tables
--
-- IMPORTANT: After running this script, you MUST expose the OncoTrials schema:
-- 1. Go to Supabase Dashboard → Settings → API
-- 2. Find "Exposed schemas" section
-- 3. Add "OncoTrials" to the list
-- 4. Save the changes

-- Create the OncoTrials schema if it doesn't exist
CREATE SCHEMA IF NOT EXISTS "OncoTrials";

-- Grant usage on schema to anon and authenticated roles (required for Supabase API access)
GRANT USAGE ON SCHEMA "OncoTrials" TO anon, authenticated, service_role;

-- Research Questions Table
CREATE TABLE IF NOT EXISTS "OncoTrials".research_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT,
    question_text TEXT NOT NULL,
    pico_json JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Papers Table
CREATE TABLE IF NOT EXISTS "OncoTrials".papers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pubmed_id TEXT UNIQUE,
    title TEXT,
    abstract TEXT,
    year INTEGER,
    journal TEXT,
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Question-Papers Link Table
CREATE TABLE IF NOT EXISTS "OncoTrials".question_papers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    question_id UUID REFERENCES "OncoTrials".research_questions(id) ON DELETE CASCADE,
    paper_id UUID REFERENCES "OncoTrials".papers(id) ON DELETE CASCADE,
    relevance_score NUMERIC,
    status TEXT DEFAULT 'candidate',
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(question_id, paper_id)
);

-- Session Logs Table (for observability)
CREATE TABLE IF NOT EXISTS "OncoTrials".session_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    payload JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Sessions Table (Phase 4: Multi-turn conversation state)
CREATE TABLE IF NOT EXISTS "OncoTrials".sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT,
    history JSONB DEFAULT '[]'::jsonb,
    current_task TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- Memories Table (Phase 4: Long-term research knowledge)
-- Note: Requires pgvector extension for embeddings
-- Run: CREATE EXTENSION IF NOT EXISTS vector; (if not already enabled)
CREATE TABLE IF NOT EXISTS "OncoTrials".memories (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT,
    category TEXT,
    content TEXT,
    embedding vector(768),  -- Using 768 dimensions (Gemini text-embedding-004 uses 768)
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Grant permissions on tables to anon and authenticated roles
GRANT ALL ON "OncoTrials".research_questions TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".papers TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".question_papers TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".session_logs TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".sessions TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".memories TO anon, authenticated, service_role;

-- Grant usage on sequences (for auto-generated UUIDs)
GRANT USAGE ON ALL SEQUENCES IN SCHEMA "OncoTrials" TO anon, authenticated, service_role;

-- Indexes for better query performance
CREATE INDEX IF NOT EXISTS idx_research_questions_created_at ON "OncoTrials".research_questions(created_at);
CREATE INDEX IF NOT EXISTS idx_papers_pubmed_id ON "OncoTrials".papers(pubmed_id);
CREATE INDEX IF NOT EXISTS idx_question_papers_question_id ON "OncoTrials".question_papers(question_id);
CREATE INDEX IF NOT EXISTS idx_question_papers_paper_id ON "OncoTrials".question_papers(paper_id);
CREATE INDEX IF NOT EXISTS idx_session_logs_session_id ON "OncoTrials".session_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_session_logs_event_type ON "OncoTrials".session_logs(event_type);
CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON "OncoTrials".sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_memories_user_id ON "OncoTrials".memories(user_id);
CREATE INDEX IF NOT EXISTS idx_memories_category ON "OncoTrials".memories(category);

-- Vector index for similarity search (requires pgvector extension)
-- Note: This will fail if pgvector extension is not enabled
-- Run: CREATE EXTENSION IF NOT EXISTS vector; first if needed
CREATE INDEX IF NOT EXISTS idx_memories_embedding ON "OncoTrials".memories 
USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Agent Logs Table (Phase 5: Observability)
CREATE TABLE IF NOT EXISTS "OncoTrials".agent_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_id TEXT UNIQUE,
    event_type TEXT NOT NULL,
    request_id TEXT,
    session_id TEXT,
    user_id TEXT,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    payload JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Agent Evaluations Table (Phase 5: Evaluation metrics)
CREATE TABLE IF NOT EXISTS "OncoTrials".agent_evaluations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_version TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    triage_accuracy NUMERIC,
    pico_avg_recall NUMERIC,
    extraction_f1 NUMERIC,
    avg_latency_ms NUMERIC,
    error_rate NUMERIC,
    total_cases INTEGER,
    metrics JSONB,
    notes TEXT
);

-- Grant permissions on Phase 5 tables
GRANT ALL ON "OncoTrials".agent_logs TO anon, authenticated, service_role;
GRANT ALL ON "OncoTrials".agent_evaluations TO anon, authenticated, service_role;

-- Indexes for observability tables
CREATE INDEX IF NOT EXISTS idx_agent_logs_event_type ON "OncoTrials".agent_logs(event_type);
CREATE INDEX IF NOT EXISTS idx_agent_logs_session_id ON "OncoTrials".agent_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_agent_logs_request_id ON "OncoTrials".agent_logs(request_id);
CREATE INDEX IF NOT EXISTS idx_agent_logs_timestamp ON "OncoTrials".agent_logs(timestamp);
CREATE INDEX IF NOT EXISTS idx_agent_evaluations_version ON "OncoTrials".agent_evaluations(agent_version);
CREATE INDEX IF NOT EXISTS idx_agent_evaluations_created_at ON "OncoTrials".agent_evaluations(created_at);

