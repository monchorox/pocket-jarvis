import base64
import datetime
import re
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/calendar.events",
]

DATA_DIR = Path(__file__).parent / "data"
CREDS_PATH = DATA_DIR / "google_credentials.json"
LEGACY_CREDS_PATH = DATA_DIR / "gmail_credentials.json"


def _sanitize_account(account: str) -> str:
    clean = re.sub(r"[^a-z0-9_-]", "", (account or "personal").strip().lower())
    return clean or "personal"


def _token_path(account: str) -> Path:
    return DATA_DIR / f"google_token_{_sanitize_account(account)}.json"


def _list_token_accounts() -> list[str]:
    if not DATA_DIR.exists():
        return []
    accounts = []
    # Support legacy single token if present
    if (DATA_DIR / "google_token.json").exists():
        accounts.append("default")
    for p in sorted(DATA_DIR.glob("google_token_*.json")):
        name = p.stem.removeprefix("google_token_")
        if name and name not in accounts:
            accounts.append(name)
    return accounts


def _resolve_creds_path() -> Path:
    if CREDS_PATH.exists():
        return CREDS_PATH
    return LEGACY_CREDS_PATH


def _get_google_creds(account: str = "personal", allow_interactive: bool = False):
    tpath = DATA_DIR / "google_token.json" if account == "default" else _token_path(account)
    creds = None
    if tpath.exists():
        creds = Credentials.from_authorized_user_file(str(tpath), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
            tpath.write_text(creds.to_json(), encoding="utf-8")
        else:
            if not allow_interactive:
                return None, (
                    f"La cuenta de Google '{account}' no está conectada. Guardá tu OAuth client en "
                    f"data/google_credentials.json y corré: uv run python jarvis.py --setup-google {account}"
                )
            cpath = _resolve_creds_path()
            if not cpath.exists():
                return None, (
                    f"No encontré {CREDS_PATH}. Descargá el JSON de OAuth Desktop App desde "
                    "Google Cloud Console (con Gmail API y Google Calendar API habilitadas) y guardalo ahí."
                )
            DATA_DIR.mkdir(parents=True, exist_ok=True)
            flow = InstalledAppFlow.from_client_secrets_file(str(cpath), SCOPES)
            creds = flow.run_local_server(port=0)
            tpath.write_text(creds.to_json(), encoding="utf-8")

    return creds, None


def _get_gmail_service(account: str = "personal", allow_interactive: bool = False):
    creds, err = _get_google_creds(account=account, allow_interactive=allow_interactive)
    if err or creds is None:
        return None, err
    return build("gmail", "v1", credentials=creds), None


def _get_calendar_service(account: str = "personal", allow_interactive: bool = False):
    creds, err = _get_google_creds(account=account, allow_interactive=allow_interactive)
    if err or creds is None:
        return None, err
    return build("calendar", "v3", credentials=creds), None


def setup_gmail_oauth(account: str = "personal") -> tuple[bool, str]:
    acc = _sanitize_account(account)
    service, err = _get_gmail_service(account=acc, allow_interactive=True)
    if err or service is None:
        return False, err or "Error desconocido autenticando Google."
    profile = service.users().getProfile(userId="me").execute()
    email_addr = profile.get("emailAddress", "desconocido")
    return True, f"Cuenta '{acc}' conectada (Gmail + Calendar) para {email_addr}."


def google_list_accounts() -> dict[str, Any]:
    accounts = _list_token_accounts()
    if not accounts:
        return {
            "ok": True,
            "accounts": [],
            "message": "No hay cuentas de Google conectadas todavía. Usá: uv run python jarvis.py --setup-google personal",
        }
    details = []
    for acc in accounts:
        email_addr = ""
        try:
            service, err = _get_gmail_service(account=acc, allow_interactive=False)
            if service and not err:
                email_addr = service.users().getProfile(userId="me").execute().get("emailAddress", "")
        except Exception:
            pass
        details.append({"account": acc, "email": email_addr})
    return {"ok": True, "accounts": details}


def _resolve_target_accounts(account: str | None) -> tuple[list[str], str | None]:
    available = _list_token_accounts()
    if not available:
        return [], (
            "Google (Gmail/Calendar) todavía no está conectado. Guardá tu OAuth client en "
            "data/google_credentials.json y corré: uv run python jarvis.py --setup-google personal"
        )
    if not account or account.strip().lower() == "all":
        return available, None
    acc = _sanitize_account(account)
    if acc not in available:
        return [], f"Cuenta '{acc}' no encontrada. Cuentas conectadas: {', '.join(available)}."
    return [acc], None


def gmail_inbox(query: str = "is:unread", max_results: int = 5, account: str = "all") -> dict[str, Any]:
    targets, err = _resolve_target_accounts(account)
    if err:
        return {"ok": False, "error": err}

    all_items: list[dict[str, Any]] = []
    errors: list[str] = []
    limit = max(1, min(int(max_results), 10))

    for acc in targets:
        service, serr = _get_gmail_service(account=acc, allow_interactive=False)
        if serr or service is None:
            errors.append(f"{acc}: {serr}")
            continue
        try:
            res = service.users().messages().list(userId="me", q=query, maxResults=limit).execute()
            for m in res.get("messages", []):
                meta = (
                    service.users()
                    .messages()
                    .get(userId="me", id=m["id"], format="metadata", metadataHeaders=["From", "To", "Subject", "Date"])
                    .execute()
                )
                headers = {h["name"].lower(): h["value"] for h in meta.get("payload", {}).get("headers", [])}
                all_items.append(
                    {
                        "account": acc,
                        "id": m["id"],
                        "from": headers.get("from", ""),
                        "to": headers.get("to", ""),
                        "subject": headers.get("subject", "(sin asunto)"),
                        "date": headers.get("date", ""),
                        "snippet": meta.get("snippet", "")[:220],
                    }
                )
        except Exception as exc:
            errors.append(f"{acc}: {exc}")

    return {"ok": True, "query": query, "accounts_checked": targets, "count": len(all_items), "messages": all_items, "errors": errors}


def _extract_plain_text(payload: dict[str, Any]) -> str:
    if payload.get("mimeType") == "text/plain" and payload.get("body", {}).get("data"):
        raw = base64.urlsafe_b64decode(payload["body"]["data"])
        return raw.decode("utf-8", errors="replace")
    for part in payload.get("parts", []) or []:
        text = _extract_plain_text(part)
        if text:
            return text
    return ""


def gmail_read_message(message_id: str, account: str = "") -> dict[str, Any]:
    targets, err = _resolve_target_accounts(account or "all")
    if err:
        return {"ok": False, "error": err}

    acc = targets[0]
    service, serr = _get_gmail_service(account=acc, allow_interactive=False)
    if serr or service is None:
        return {"ok": False, "error": serr}

    try:
        msg = service.users().messages().get(userId="me", id=message_id.strip(), format="full").execute()
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        body = _extract_plain_text(msg.get("payload", {})).strip() or msg.get("snippet", "")
        if len(body) > 2500:
            body = body[:2500] + "\n... [truncado]"
        return {
            "ok": True,
            "account": acc,
            "id": message_id,
            "from": headers.get("from", ""),
            "subject": headers.get("subject", "(sin asunto)"),
            "date": headers.get("date", ""),
            "body": body,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def gmail_create_draft(to: str, subject: str, body: str, account: str = "") -> dict[str, Any]:
    targets, err = _resolve_target_accounts(account or "all")
    if err:
        return {"ok": False, "error": err}

    acc = targets[0]
    service, serr = _get_gmail_service(account=acc, allow_interactive=False)
    if serr or service is None:
        return {"ok": False, "error": serr}

    try:
        email = EmailMessage()
        email["To"] = to.strip()
        email["Subject"] = subject.strip()
        email.set_content(body.strip())
        encoded = base64.urlsafe_b64encode(email.as_bytes()).decode("utf-8")
        draft = service.users().drafts().create(userId="me", body={"message": {"raw": encoded}}).execute()
        return {
            "ok": True,
            "account": acc,
            "draft_id": draft.get("id"),
            "to": to,
            "subject": subject,
            "message": f"Borrador guardado en Gmail ({acc}). No se envió automáticamente por seguridad.",
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def calendar_list_events(days_ahead: int = 7, max_results: int = 10, account: str = "all") -> dict[str, Any]:
    targets, err = _resolve_target_accounts(account)
    if err:
        return {"ok": False, "error": err}

    all_events: list[dict[str, Any]] = []
    errors: list[str] = []
    now = datetime.datetime.now(datetime.timezone.utc)
    end = now + datetime.timedelta(days=max(1, min(int(days_ahead), 60)))

    for acc in targets:
        service, serr = _get_calendar_service(account=acc, allow_interactive=False)
        if serr or service is None:
            errors.append(f"{acc}: {serr}")
            continue
        try:
            res = (
                service.events()
                .list(
                    calendarId="primary",
                    timeMin=now.isoformat(),
                    timeMax=end.isoformat(),
                    maxResults=max(1, min(int(max_results), 20)),
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
            )
            for ev in res.get("items", []):
                start = ev.get("start", {}).get("dateTime") or ev.get("start", {}).get("date", "")
                end_t = ev.get("end", {}).get("dateTime") or ev.get("end", {}).get("date", "")
                all_events.append(
                    {
                        "account": acc,
                        "id": ev.get("id", ""),
                        "summary": ev.get("summary", "(sin título)"),
                        "start": start,
                        "end": end_t,
                        "location": ev.get("location", ""),
                    }
                )
        except Exception as exc:
            errors.append(f"{acc}: {exc}")

    all_events.sort(key=lambda e: e.get("start", ""))
    return {"ok": True, "accounts_checked": targets, "days_ahead": days_ahead, "count": len(all_events), "events": all_events, "errors": errors}


def calendar_create_event(
    summary: str,
    start_iso: str,
    end_iso: str,
    description: str = "",
    account: str = "",
) -> dict[str, Any]:
    targets, err = _resolve_target_accounts(account or "all")
    if err:
        return {"ok": False, "error": err}

    acc = targets[0]
    service, serr = _get_calendar_service(account=acc, allow_interactive=False)
    if serr or service is None:
        return {"ok": False, "error": serr}

    try:
        local_tz = datetime.datetime.now().astimezone().tzinfo

        def _normalize(ts: str) -> str:
            dt = datetime.datetime.fromisoformat(ts.strip())
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=local_tz)
            return dt.isoformat()

        body = {
            "summary": summary.strip(),
            "description": description.strip(),
            "start": {"dateTime": _normalize(start_iso)},
            "end": {"dateTime": _normalize(end_iso)},
        }
        created = service.events().insert(calendarId="primary", body=body).execute()
        return {
            "ok": True,
            "account": acc,
            "id": created.get("id"),
            "summary": created.get("summary"),
            "start": created.get("start", {}).get("dateTime"),
            "link": created.get("htmlLink", ""),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
