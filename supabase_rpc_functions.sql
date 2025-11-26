-- RPC Functions for Phase 4: Sessions & Memory
-- Run this in your Supabase SQL Editor AFTER creating the tables and enabling pgvector extension

-- First, enable pgvector extension if not already enabled
CREATE EXTENSION IF NOT EXISTS vector;

-- Function to match memories using vector similarity search
-- Note: RPC functions in Supabase must be in the public schema to be callable via API
-- This function accesses the OncoTrials.memories table
CREATE OR REPLACE FUNCTION match_memories(
  query_embedding vector(768),
  user_filter TEXT,
  match_threshold FLOAT DEFAULT 0.7,
  match_count INT DEFAULT 5
)
RETURNS TABLE (
  id UUID,
  content TEXT,
  category TEXT,
  similarity FLOAT
)
LANGUAGE plpgsql
SECURITY DEFINER
AS $$
BEGIN
  RETURN QUERY
  SELECT 
    m.id,
    m.content,
    m.category,
    1 - (m.embedding <=> query_embedding) AS similarity
  FROM "OncoTrials".memories m
  WHERE m.user_id = user_filter
    AND (1 - (m.embedding <=> query_embedding)) > match_threshold
  ORDER BY m.embedding <=> query_embedding
  LIMIT match_count;
END;
$$;

-- Grant execute permission on the function
GRANT EXECUTE ON FUNCTION match_memories(vector, TEXT, FLOAT, INT) TO anon, authenticated, service_role;
