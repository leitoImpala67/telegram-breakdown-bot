from pathlib import Path
import sys, types
from unittest.mock import MagicMock

# The repository's SDK import is replaced with a local mock; no Supabase project is contacted.
sys.modules.setdefault('supabase', types.SimpleNamespace(create_client=MagicMock()))
from bot.database.repository import Repository

def test_database_migration_has_idempotency_and_relations():
    sql=(Path(__file__).resolve().parents[1]/'migrations/001_initial_schema.sql').read_text(encoding='utf-8')
    assert 'telegram_update_id bigint not null unique' in sql
    assert 'references public.drivers(id)' in sql
    assert 'references public.requests(id)' in sql

def test_driver_lookup_uses_supabase_query_mock():
    repo=Repository.__new__(Repository); repo.client=MagicMock()
    query=repo.client.table.return_value.select.return_value.eq.return_value.limit.return_value.execute
    query.return_value.data=[{'telegram_id':123}]
    import asyncio
    assert asyncio.run(repo.get_driver(123)) == {'telegram_id':123}
