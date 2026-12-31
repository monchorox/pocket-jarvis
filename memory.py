import datetime
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

MEMORY_PATH = Path(__file__).parent / "data" / "memory.json"


def _load_raw() -> dict[str, Any]:
    if not MEMORY_PATH.exists():
        return {"facts": {}, "notes": []}
    try:
        data = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"facts": {}, "notes": []}
        data.setdefault("facts", {})
        data.setdefault("notes", [])
        return data
    except Exception:
        return {"facts": {}, "notes": []}


def _save_raw(data: dict[str, Any]) -> None:
    _write_snapshot(MEMORY_PATH, data)


def _read_snapshot(path: Path) -> dict[str, Any]:
    # Unlike _load_raw, a backup must not silently turn damaged data into empty memory.
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("facts"), dict) or not isinstance(data.get("notes"), list):
        raise ValueError("Se esperaba un objeto con facts y una lista de notes.")
    if not all(isinstance(value, str) for value in data["facts"].values()):
        raise ValueError("Los valores de facts deben ser texto.")
    for note in data["notes"]:
        if not isinstance(note, dict) or not all(isinstance(note.get(k), str) for k in ("text", "created_at")):
            raise ValueError("Cada nota debe tener text y created_at de tipo texto.")
    return {"facts": data["facts"], "notes": data["notes"]}


def _write_snapshot(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False)
    try:
        with tmp:
            json.dump(data, tmp, ensure_ascii=False, indent=2)
        Path(tmp.name).replace(path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def export_memory(dest_path: str | Path) -> dict[str, Any]:
    """Save facts and notes without the display indexes added by list_memory."""
    try:
        data = _read_snapshot(MEMORY_PATH) if MEMORY_PATH.exists() else {"facts": {}, "notes": []}
        _write_snapshot(Path(dest_path), data)
    except (OSError, ValueError, RecursionError) as exc:
        return {"ok": False, "error": f"No se pudo exportar la memoria: {exc}"}
    return {"ok": True, "facts": len(data["facts"]), "notes": len(data["notes"])}


def import_memory(src_path: str | Path, merge: bool = True) -> dict[str, Any]:
    """Restore a snapshot. Imported facts win ties and notes keep their first occurrence."""
    try:
        incoming = _read_snapshot(Path(src_path))
        data = _read_snapshot(MEMORY_PATH) if merge and MEMORY_PATH.exists() else {"facts": {}, "notes": []}
        data["facts"].update(incoming["facts"])
        seen = set()
        notes = []
        for note in data["notes"] + incoming["notes"]:
            key = (note["text"], note["created_at"])
            if key not in seen:
                seen.add(key)
                notes.append(note)
        data["notes"] = notes
        _write_snapshot(MEMORY_PATH, data)
    except (OSError, ValueError, RecursionError) as exc:
        return {"ok": False, "error": f"No se pudo importar la memoria: {exc}"}
    return {"ok": True, "facts": len(data["facts"]), "notes": len(data["notes"])}


def remember_fact(key: str, value: str) -> dict[str, Any]:
    k = key.strip()
    v = value.strip()
    if not k or not v:
        return {"ok": False, "error": "Necesito tanto la clave como el valor."}
    data = _load_raw()
    data["facts"][k] = v
    _save_raw(data)
    return {"ok": True, "saved": {k: v}}


def add_note(text: str) -> dict[str, Any]:
    t = text.strip()
    if not t:
        return {"ok": False, "error": "La nota está vacía."}
    data = _load_raw()
    entry = {
        "text": t,
        "created_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    data["notes"].append(entry)
    _save_raw(data)
    return {"ok": True, "index": len(data["notes"]), "note": entry}


def list_memory() -> dict[str, Any]:
    data = _load_raw()
    notes_indexed = [
        {"index": i + 1, "text": n.get("text", ""), "created_at": n.get("created_at", "")}
        for i, n in enumerate(data.get("notes", []))
    ]
    return {"ok": True, "facts": data.get("facts", {}), "notes": notes_indexed}


def search_memory(query: str) -> dict[str, Any]:
    """Find facts and notes that contain the query, ignoring case. Notes keep their list_memory index."""
    q = query.strip().casefold()
    if not q:
        return {"ok": False, "error": "Necesito un texto para buscar."}
    data = list_memory()
    return {
        "ok": True,
        "facts": {k: v for k, v in data["facts"].items() if q in k.casefold() or q in str(v).casefold()},
        "notes": [n for n in data["notes"] if q in str(n["text"]).casefold()],
    }


def delete_memory(target: str) -> dict[str, Any]:
    t = target.strip()
    data = _load_raw()
    if t in data["facts"]:
        del data["facts"][t]
        _save_raw(data)
        return {"ok": True, "deleted_fact": t}
    if t.isdigit():
        idx = int(t) - 1
        if 0 <= idx < len(data["notes"]):
            removed = data["notes"].pop(idx)
            _save_raw(data)
            return {"ok": True, "deleted_note": removed}
    return {"ok": False, "error": f"No encontré '{t}' en la memoria."}


def format_memory_for_prompt() -> str:
    data = _load_raw()
    facts = data.get("facts", {})
    notes = data.get("notes", [])
    if not facts and not notes:
        return ""
    lines = ["\nMEMORIA PERSISTENTE DEL USUARIO (recordá esto naturalmente):"]
    for k, v in list(facts.items())[:25]:
        lines.append(f"- {k}: {v}")
    if notes:
        lines.append("Notas/pendientes guardados:")
        for i, n in enumerate(notes[-15:], 1):
            lines.append(f"  {i}. {n.get('text', '')} ({n.get('created_at', '')})")
    return "\n".join(lines)
