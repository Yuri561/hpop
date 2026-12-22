from supabase import create_client, Client
from supabase.client import ClientOptions
from config.config import settings

def get_supabase() -> Client:
    options = ClientOptions(schema=settings.database_schema)
    return create_client(
        settings.supabase_url,
        settings.supabase_key,
        options=options
    )
