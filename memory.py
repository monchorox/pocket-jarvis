import datetime
import json
from pathlib import Path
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
    MEMORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    MEMORY_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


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
