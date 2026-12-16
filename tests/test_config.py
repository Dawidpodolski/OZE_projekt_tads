from app.config import normalize_database_url

def test_postgres_scheme_is_replaced():
    assert normalize_database_url("postgres://u:p@host/db") == "postgresql://u:p@host/db"

def test_other_urls_are_unchanged():
    assert normalize_database_url("sqlite:///dev.db") == "sqlite:///dev.db"
