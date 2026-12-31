import json

import pytest

import memory


def test_empty_memory_returns_defaults_and_empty_prompt(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", tmp_path / "memory.json")

    res = memory.list_memory()
    assert res == {"ok": True, "facts": {}, "notes": []}
    assert memory.format_memory_for_prompt() == ""


def test_remember_fact_and_delete_fact(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", tmp_path / "memory.json")

    assert memory.remember_fact("   ", "val")["ok"] is False
    assert memory.remember_fact("key", "   ")["ok"] is False

    saved = memory.remember_fact("ciudad", "Mendoza")
    assert saved == {"ok": True, "saved": {"ciudad": "Mendoza"}}

    listed = memory.list_memory()
    assert listed["facts"] == {"ciudad": "Mendoza"}
    assert "ciudad: Mendoza" in memory.format_memory_for_prompt()

    deleted = memory.delete_memory("ciudad")
    assert deleted == {"ok": True, "deleted_fact": "ciudad"}
    assert memory.list_memory()["facts"] == {}


def test_add_list_and_delete_notes_by_1_based_index(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", tmp_path / "memory.json")

    assert memory.add_note("   ")["ok"] is False

    first = memory.add_note("Revisar PRs de mcp-trace")
    second = memory.add_note("Subir CI a pocket-jarvis")
    assert first["ok"] is True and first["index"] == 1
    assert second["ok"] is True and second["index"] == 2

    listed = memory.list_memory()
    assert [n["index"] for n in listed["notes"]] == [1, 2]
    assert listed["notes"][0]["text"] == "Revisar PRs de mcp-trace"
    assert "Notas/pendientes guardados:" in memory.format_memory_for_prompt()

    deleted = memory.delete_memory("1")
    assert deleted["ok"] is True
    assert deleted["deleted_note"]["text"] == "Revisar PRs de mcp-trace"

    missing = memory.delete_memory("99")
    assert missing["ok"] is False


def test_corrupt_memory_json_recovers_gracefully(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    path.write_text("{not valid json", encoding="utf-8")
    monkeypatch.setattr(memory, "MEMORY_PATH", path)

    assert memory.list_memory() == {"ok": True, "facts": {}, "notes": []}
    assert memory.remember_fact("os", "Windows")["ok"] is True
    assert memory.list_memory()["facts"] == {"os": "Windows"}


@pytest.fixture
def memory_file(tmp_path, monkeypatch):
    path = tmp_path / "memory.json"
    monkeypatch.setattr(memory, "MEMORY_PATH", path)
    memory.remember_fact("city", "Bogotá")
    memory.add_note("Revisar mañana")
    return path


def test_export_and_replace_memory(memory_file, tmp_path):
    backup = tmp_path / "backups" / "snapshot.json"
    assert memory.export_memory(str(backup))["ok"]
    snapshot = backup.read_text(encoding="utf-8")
    assert '\n  "facts"' in snapshot and "Bogotá" in snapshot
    assert json.loads(snapshot) == json.loads(memory_file.read_text(encoding="utf-8"))

    memory.remember_fact("other", "value")
    memory.add_note("New note")
    assert memory.import_memory(backup, merge=False)["ok"]
    assert json.loads(memory_file.read_text(encoding="utf-8")) == json.loads(snapshot)


def test_merge_is_repeatable_and_compares_both_note_fields(memory_file, tmp_path):
    first = memory.list_memory()["notes"][0]
    later = {"text": first["text"], "created_at": "2001-01-01 12:00"}
    different = {"text": "Otra nota", "created_at": first["created_at"]}
    backup = tmp_path / "snapshot.json"
    memory.remember_fact("language", "en")
    payload = {"facts": {"language": "es"}, "notes": [first, later, later, different]}
    backup.write_text(json.dumps(payload), encoding="utf-8")

    for _ in range(2):
        assert memory.import_memory(str(backup))["ok"]
        restored = memory.list_memory()
        assert restored["facts"] == {"city": "Bogotá", "language": "es"}
        assert restored["notes"] == [first, {"index": 2, **later}, {"index": 3, **different}]


@pytest.mark.parametrize(
    "contents",
    [
        None,
        b"invalid",
        b"\xff",
        b"[]",
        b'{"facts":{}}',
        b'{"facts":[],"notes":[]}',
        b'{"facts":{},"notes":{}}',
        b'{"facts":{},"notes":[{"text":"incomplete"}]}',
        b'{"facts":{"city":2},"notes":[]}',
        b'{"facts":{},"notes":[{"text":[],"created_at":"now"}]}',
    ],
)
def test_invalid_import_preserves_memory(memory_file, tmp_path, contents):
    before = memory_file.read_bytes()
    backup = tmp_path / "snapshot.json"
    if contents is not None:
        backup.write_bytes(contents)
    for merge in (True, False):
        result = memory.import_memory(backup, merge=merge)
        assert result["ok"] is False and result["error"]
        assert memory_file.read_bytes() == before


def test_corrupt_local_memory_does_not_overwrite_backup_or_merge(memory_file, tmp_path):
    backup = tmp_path / "good.json"
    original = memory_file.read_bytes()
    backup.write_bytes(original)
    memory_file.write_bytes(b"broken")
    assert memory.export_memory(backup)["ok"] is False
    assert backup.read_bytes() == original
    assert memory.import_memory(backup)["ok"] is False
    assert memory_file.read_bytes() == b"broken"
    assert memory.import_memory(backup, merge=False)["ok"]
    assert memory_file.read_bytes() == original


def test_import_into_new_memory_and_replace_deduplicate_notes(tmp_path, monkeypatch):
    monkeypatch.setattr(memory, "MEMORY_PATH", tmp_path / "new" / "memory.json")
    note = {"text": "Café", "created_at": "2026-01-01 12:00"}
    backup = tmp_path / "snapshot.json"
    backup.write_text(json.dumps({"facts": {}, "notes": [note, note]}), encoding="utf-8")
    for merge in (True, False):
        assert memory.import_memory(backup, merge=merge) == {"ok": True, "facts": 0, "notes": 1}
        assert memory.list_memory()["notes"] == [{"index": 1, **note}]


def test_failed_write_leaves_previous_snapshot_intact(memory_file, tmp_path, monkeypatch):
    backup = tmp_path / "snapshot.json"
    backup.write_bytes(b"previous backup")

    def fail_write(data, stream, **kwargs):
        stream.write("{")
        raise OSError("disk full")

    monkeypatch.setattr(json, "dump", fail_write)
    assert memory.export_memory(backup)["ok"] is False
    assert backup.read_bytes() == b"previous backup"
    assert set(tmp_path.iterdir()) == {memory_file, backup}


def test_saving_leaves_no_temporary_files(memory_file, tmp_path):
    memory.remember_fact("language", "es")
    memory.delete_memory("city")
    assert set(tmp_path.iterdir()) == {memory_file}
    assert memory.list_memory()["facts"] == {"language": "es"}


def test_interrupted_save_keeps_the_previous_memory(memory_file, tmp_path, monkeypatch):
    before = memory_file.read_bytes()

    def fail_write(data, stream, **kwargs):
        stream.write("{")
        raise OSError("disk full")

    monkeypatch.setattr(json, "dump", fail_write)
    with pytest.raises(OSError, match="disk full"):
        memory.add_note("Nota nueva")
    assert memory_file.read_bytes() == before
    assert set(tmp_path.iterdir()) == {memory_file}


def test_search_memory_matches_facts_and_notes(memory_file):
    memory.remember_fact("Equipo favorito", "Independiente")
    memory.add_note("Comprar pasajes a BOGOTÁ")
    notes = memory.list_memory()["notes"]

    assert memory.search_memory("  bogotá ") == {"ok": True, "facts": {"city": "Bogotá"}, "notes": [notes[1]]}
    assert notes[1]["index"] == 2
    assert memory.search_memory("EQUIPO")["facts"] == {"Equipo favorito": "Independiente"}
    assert memory.search_memory("revisar") == {"ok": True, "facts": {}, "notes": [notes[0]]}


def test_search_memory_without_a_match_or_a_query(memory_file):
    assert memory.search_memory("no existe") == {"ok": True, "facts": {}, "notes": []}
    empty = memory.search_memory("   ")
    assert empty["ok"] is False and empty["error"]
