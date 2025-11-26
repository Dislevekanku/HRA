# Phase 4 Quick Start

## Critical Setup Steps

### 1. Enable pgvector Extension

Run in Supabase SQL Editor:
```sql
CREATE EXTENSION IF NOT EXISTS vector;
```

### 2. Create Phase 4 Tables

Run the updated `supabase_schema.sql` in Supabase SQL Editor. This adds:
- `sessions` table
- `memories` table with vector(768) column

### 3. Create RPC Function

Run `supabase_rpc_functions.sql` in Supabase SQL Editor. This creates:
- `match_memories` function for vector similarity search

**Important**: The RPC function must be in the `public` schema (not OncoTrials) to be callable via Supabase API.

### 4. Verify Tables Exist

Check in Supabase Dashboard:
- Database → Schemas → OncoTrials
- You should see `sessions` and `memories` tables

### 5. Test

```powershell
python test_sessions_memory.py
```

## If Tables Don't Exist

The error "Could not find the table 'OncoTrials.sessions'" means the tables haven't been created yet.

**Solution**: Run the updated `supabase_schema.sql` file in Supabase SQL Editor.

## If pgvector Extension Error

Error: "extension 'vector' does not exist"

**Solution**: 
1. Go to Supabase Dashboard → Database → Extensions
2. Search for "vector"
3. Enable it, OR
4. Run: `CREATE EXTENSION IF NOT EXISTS vector;` in SQL Editor

