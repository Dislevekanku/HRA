"""
Supabase client configuration and initialization.
"""
import sys
from pathlib import Path
from supabase import create_client, Client
from supabase.client import ClientOptions
from typing import Optional

# Add parent directory to path for config import
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from config.settings import settings
except ImportError:
    # Fallback for direct execution
    import os
    from dotenv import load_dotenv
    load_dotenv()
    
    class Settings:
        SUPABASE_URL = os.getenv("SUPABASE_URL")
        SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY")
        SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY") or os.getenv("SUPABASE_SERVICE_KEY")
        SUPABASE_SCHEMA = os.getenv("SUPABASE_SCHEMA", "OncoTrials")
    
    settings = Settings()

SUPABASE_URL = settings.SUPABASE_URL
# Use service role key (or service key alias) if available, otherwise anon key
if hasattr(settings, 'supabase_service_key'):
    SUPABASE_KEY = settings.supabase_service_key or settings.SUPABASE_ANON_KEY
else:
    SUPABASE_KEY = settings.SUPABASE_SERVICE_ROLE_KEY or getattr(settings, 'SUPABASE_SERVICE_KEY', None) or settings.SUPABASE_ANON_KEY

# Schema name
SCHEMA_NAME = settings.SUPABASE_SCHEMA

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "Supabase credentials not found. Please set SUPABASE_URL and "
        "SUPABASE_ANON_KEY (or SUPABASE_SERVICE_ROLE_KEY) in your .env file."
    )

# Create Supabase client with custom schema
# In supabase-py 2.0+, use ClientOptions to specify the schema
supabase: Client = create_client(
    SUPABASE_URL, 
    SUPABASE_KEY,
    options=ClientOptions(schema=SCHEMA_NAME)
)

