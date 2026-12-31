"""Alembic migration lifecycle test: upgrade head -> downgrade -> re-upgrade."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect


def test_alembic_upgrade_downgrade_reupgrade(tmp_path: Path) -> None:
    db_file = tmp_path / "migration_test.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    backend_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "alembic"))
    cfg.set_main_option("sqlalchemy.url", db_url)

    # Upgrade to head (0001_initial_schema -> 0002_automation_tables)
    command.upgrade(cfg, "head")
    engine = create_engine(db_url)
    try:
        tables = set(inspect(engine).get_table_names())
        assert "automation_rules" in tables
        assert "automation_executions" in tables
        uqs = {c["name"] for c in inspect(engine).get_unique_constraints("automation_executions")}
        assert "uq_automation_rule_idempotency" in uqs

        # Downgrade to 0001_initial_schema removes automation tables cleanly
        command.downgrade(cfg, "0001_initial_schema")
        tables_after_down = set(inspect(engine).get_table_names())
        assert "automation_rules" not in tables_after_down
        assert "automation_executions" not in tables_after_down

        # Re-upgrade back to head succeeds cleanly
        command.upgrade(cfg, "head")
        tables_after_reup = set(inspect(engine).get_table_names())
        assert "automation_rules" in tables_after_reup
        assert "automation_executions" in tables_after_reup
    finally:
        engine.dispose()
