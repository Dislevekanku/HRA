# Phase 4 Setup Guide: Sessions & Memory

This guide will help you set up Phase 4 features: multi-turn conversations and long-term memory.

## Prerequisites

1. Phase 3 must be complete (Supabase integration working)
2. pgvector extension must be enabled in Supabase

## Step 1: Enable pgvector Extension

1. Go to Supabase Dashboard → **SQL Editor**
2. Run this command:
   ```sql
   CREATE EXTENSION IF NOT EXISTS vector;
   ```
3. Verify it's enabled by checking **Database** → **Extensions**

## Step 2: Create Phase 4 Tables

1. In Supabase SQL Editor, run the updated `supabase_schema.sql`
   - This will create the `sessions` and `memories` tables
   - If you already ran the schema before, you can run just the new table definitions

2. Verify tables were created:
   - Go to **Database** → **Schemas** → **OncoTrials**
   - You should see:
     - `sessions` table
     - `memories` table

## Step 3: Create RPC Function for Memory Search

1. In Supabase SQL Editor, run `supabase_rpc_functions.sql`
   - This creates the `match_memories` function for vector similarity search
   - The function must be in the `public` schema to be callable via API

2. Verify the function:
   - Go to **Database** → **Functions**
   - You should see `match_memories` function

## Step 4: Test the Setup

Run the test script:

```powershell
python test_sessions_memory.py
```

This will test:
- Session creation and message history
- Memory storage with embeddings
- Memory retrieval using vector search
- Full pipeline integration

## Step 5: Use Sessions & Memory

### In Your Code

The pipeline now automatically:
- Creates sessions for multi-turn conversations
- Retrieves relevant memories before synthesis
- Stores insights after each research query
- Maintains conversation history

### Example Usage

```python
from agents import run_full_pipeline

# First query - creates new session
result1 = run_full_pipeline(
    raw_query="What are the cardiovascular benefits of metformin?",
    user_id="researcher_1",
    use_memory=True
)

# Second query - uses same session, retrieves relevant memories
result2 = run_full_pipeline(
    raw_query="What about side effects?",
    session_id=session_id,  # Reuse from first query
    user_id="researcher_1",
    use_memory=True
)
```

## Memory Categories

The system stores memories in these categories:
- `research_insight`: Key research findings and insights
- `extracted_finding`: Specific study findings
- `hypothesis`: Research hypotheses
- `dataset_meta`: Dataset metadata (future)
- `patient_subgroup`: Patient subgroup descriptions (future)

## Troubleshooting

### "pgvector extension not found"
- Run: `CREATE EXTENSION IF NOT EXISTS vector;` in Supabase SQL Editor

### "Function match_memories does not exist"
- Run `supabase_rpc_functions.sql` in Supabase SQL Editor
- Ensure the function is in the `public` schema

### "Vector dimension mismatch"
- Gemini text-embedding-004 uses 768 dimensions
- Ensure your `memories.embedding` column is `vector(768)`

### Memory retrieval returns empty
- This is normal for the first few queries (no memories stored yet)
- Memories accumulate over time as you use the system

## Next Steps

- Memory will build up as you use the system
- Each research query stores new insights
- Future queries will retrieve relevant past insights
- The agent becomes more context-aware over time

