from __future__ import annotations

from datetime import date, timedelta
import sys
from pathlib import Path

from typer.testing import CliRunner

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from todotool.cli import app

runner = CliRunner()


def test_1on1_requires_report(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    result = runner.invoke(app, ["add", "--type", "1on1", "Discuss growth plan"])
    assert result.exit_code != 0


def test_default_list_shows_open_non_archived_only(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))

    assert runner.invoke(app, ["add", "Ship Q3 draft"]).exit_code == 0
    assert runner.invoke(
        app, ["add", "--type", "1on1", "--report", "alex", "Promotion timeline"]
    ).exit_code == 0

    out = runner.invoke(app, ["list"])
    assert out.exit_code == 0
    assert "Ship Q3 draft" in out.stdout
    assert "Promotion timeline" in out.stdout


def test_complete_and_relay_type_rules_and_closed_filter(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))

    runner.invoke(app, ["add", "Close expense follow-up"])
    runner.invoke(app, ["add", "--type", "1on1", "--report", "sam", "Talk about onboarding"])

    wrong_complete = runner.invoke(app, ["complete", "2"])
    assert wrong_complete.exit_code != 0

    wrong_relay = runner.invoke(app, ["relay", "1"])
    assert wrong_relay.exit_code != 0

    assert runner.invoke(app, ["complete", "1"]).exit_code == 0
    assert runner.invoke(app, ["relay", "2"]).exit_code == 0

    default_list = runner.invoke(app, ["list"])
    assert "No items found." in default_list.stdout

    closed_list = runner.invoke(app, ["list", "--closed"])
    assert "Close expense follow-up" in closed_list.stdout
    assert "Talk about onboarding" in closed_list.stdout


def test_archived_hidden_unless_archived_flag(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))

    runner.invoke(app, ["add", "Prepare roadmap doc"])
    runner.invoke(app, ["archive", "1"])

    default_list = runner.invoke(app, ["list"])
    assert "Prepare roadmap doc" not in default_list.stdout

    archived_list = runner.invoke(app, ["list", "--archived"])
    assert "Prepare roadmap doc" in archived_list.stdout


def test_search_respects_closed_and_archived_filters(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))

    runner.invoke(app, ["add", "Release checklist"])
    runner.invoke(app, ["complete", "1"])
    runner.invoke(app, ["add", "Release notes"])
    runner.invoke(app, ["archive", "2"])

    default_search = runner.invoke(app, ["search", "Release"])
    assert "No items found." in default_search.stdout

    closed_search = runner.invoke(app, ["search", "Release", "--closed"])
    assert "Release checklist" in closed_search.stdout
    assert "Release notes" not in closed_search.stdout

    archived_search = runner.invoke(app, ["search", "Release", "--archived"])
    assert "Release notes" in archived_search.stdout
    assert "Release checklist" not in archived_search.stdout

    all_search = runner.invoke(app, ["search", "Release", "--closed", "--archived"])
    assert "Release checklist" in all_search.stdout
    assert "Release notes" in all_search.stdout


def test_edit_due_dates_and_search_filters(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    today = date.today().isoformat()

    added = runner.invoke(app, ["add", "--type", "1on1", "--report", "alex", "Discuss goals"])
    assert added.exit_code == 0
    assert runner.invoke(
        app,
        ["edit", "1", "--text", "Review goals", "--report", "alexandra", "--due", today],
    ).exit_code == 0

    out = runner.invoke(
        app, ["search", "Review", "--type", "1on1", "--report", "alexandra", "--due", "today"]
    )
    assert out.exit_code == 0
    assert "Review goals" in out.stdout
    assert f"due={today}" in out.stdout

    invalid_date = runner.invoke(app, ["add", "Invalid date", "--due", "20260101"])
    assert invalid_date.exit_code != 0

    assert runner.invoke(app, ["edit", "1", "--clear-due"]).exit_code == 0
    no_due = runner.invoke(app, ["list", "--due", "today"])
    assert "No items found." in no_due.stdout


def test_reopen_and_unarchive(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert runner.invoke(app, ["add", "Restore this item"]).exit_code == 0
    assert runner.invoke(app, ["complete", "1"]).exit_code == 0
    assert runner.invoke(app, ["archive", "1"]).exit_code == 0

    assert runner.invoke(app, ["reopen", "1"]).exit_code == 0
    assert runner.invoke(app, ["unarchive", "1"]).exit_code == 0
    out = runner.invoke(app, ["list"])
    assert out.exit_code == 0
    assert "Restore this item" in out.stdout
    assert "open" in out.stdout


def test_relay_outcome_and_follow_up_link(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert runner.invoke(
        app, ["add", "--type", "1on1", "--report", "alex", "Discuss launch"]
    ).exit_code == 0
    assert runner.invoke(app, ["relay", "1", "--outcome", "Owner assigned"]).exit_code == 0
    assert runner.invoke(app, ["follow-up", "1", "Send launch notes"]).exit_code == 0

    out = runner.invoke(app, ["list", "--closed"])
    assert out.exit_code == 0
    assert "outcome=Owner assigned" in out.stdout
    assert "follow-up-for=1" in out.stdout


def test_due_overdue_filter(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    overdue = (date.today() - timedelta(days=1)).isoformat()
    assert runner.invoke(app, ["add", "Past due", "--due", overdue]).exit_code == 0
    assert runner.invoke(app, ["add", "Due today", "--due", date.today().isoformat()]).exit_code == 0

    out = runner.invoke(app, ["list", "--due", "overdue"])
    assert out.exit_code == 0
    assert "Past due" in out.stdout
    assert "Due today" not in out.stdout


def test_existing_database_is_migrated(monkeypatch, tmp_path):
    import sqlite3

    monkeypatch.setenv("HOME", str(tmp_path))
    app_dir = tmp_path / ".todotool"
    app_dir.mkdir()
    conn = sqlite3.connect(app_dir / "items.db")
    conn.executescript(
        """
        CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type TEXT NOT NULL,
            text TEXT NOT NULL,
            report TEXT,
            status TEXT NOT NULL DEFAULT 'open',
            archived INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            closed_at TEXT,
            archived_at TEXT,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        INSERT INTO items(type, text) VALUES('todo', 'Existing item');
        """
    )
    conn.close()

    out = runner.invoke(app, ["list"])
    assert out.exit_code == 0
    assert "Existing item" in out.stdout
    assert runner.invoke(app, ["edit", "1", "--due", date.today().isoformat()]).exit_code == 0
