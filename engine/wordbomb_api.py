# engine/wordbomb_api.py
from __future__ import annotations

from pathlib import Path
import requests
from json import JSONDecodeError

# Project paths
ENGINE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ENGINE_DIR.parent
DATA_DIR = PROJECT_ROOT / "data"

TOKEN_FILE = str(DATA_DIR / "token.txt")
REFRESH_TOKEN_FILE = str(DATA_DIR / "refresh_token.txt")

TOKEN: str | None = None
REFRESH_TOKEN: str | None = None


def save_token(new_token: str, path: str = TOKEN_FILE) -> None:
    global TOKEN
    new_token = new_token.strip().strip('"')
    if not new_token:
        raise ValueError("Refusing to save empty token")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_token)
    TOKEN = new_token


def load_token(path: str = TOKEN_FILE) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            token = f.read().strip()
        if not token:
            raise ValueError("Token file is empty")
        return token
    except Exception as e:
        raise RuntimeError(f"Could not read API token from {path}: {e}")


def load_refresh_token(path: str = REFRESH_TOKEN_FILE) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            tok = f.read().strip()
        if not tok:
            raise ValueError("Refresh token file is empty")
        return tok
    except Exception as e:
        raise RuntimeError(f"Could not read refresh token from {path}: {e}")


def save_refresh_token(new_refresh: str, path: str = REFRESH_TOKEN_FILE) -> None:
    new_refresh = new_refresh.strip().strip('"')
    if not new_refresh:
        raise ValueError("Refusing to save empty refresh token")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(new_refresh)


def _load_tokens_from_disk() -> bool:
    """
    Load TOKEN + REFRESH_TOKEN from disk if not loaded yet.
    IMPORTANT: this function does NOT refresh (no recursion).
    Returns True if we have at least a refresh token.
    """
    global TOKEN, REFRESH_TOKEN

    if TOKEN is None:
        try:
            TOKEN = load_token()
        except Exception as e:
            print(f"[TOKEN] Warning: Could not load access token: {e}")
            TOKEN = None

    if REFRESH_TOKEN is None:
        try:
            REFRESH_TOKEN = load_refresh_token()
        except Exception as e:
            print(f"[TOKEN] Error: Could not load refresh token: {e}")
            REFRESH_TOKEN = None

    return bool(REFRESH_TOKEN)


def refresh_wordbomb_token() -> str:
    """
    Use refresh_token to obtain a new JWT 'token' from /discord_token.
    Saves token + refresh_token (if rotated).
    """
    global TOKEN, REFRESH_TOKEN

    if not _load_tokens_from_disk():
        raise RuntimeError("No refresh token available. Check data/refresh_token.txt")

    url = "https://server.wordbomb.io/discord_token"
    payload = {"refresh_token": REFRESH_TOKEN}

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://wordbomb.io",
        "Referer": "https://wordbomb.io/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    }

    resp = requests.post(url, json=payload, headers=headers, timeout=8)

    if resp.status_code != 200:
        raise RuntimeError(f"discord_token refresh failed: HTTP {resp.status_code} {resp.text[:200]!r}")

    try:
        data = resp.json()
    except JSONDecodeError:
        raise RuntimeError(f"discord_token refresh returned non-JSON: {resp.text[:200]!r}")

    jwt_token = data.get("token")
    if not jwt_token:
        raise RuntimeError("discord_token response missing 'token' field")

    save_token(str(jwt_token))
    TOKEN = str(jwt_token)

    new_refresh = data.get("refresh_token")
    if new_refresh:
        save_refresh_token(str(new_refresh))
        REFRESH_TOKEN = str(new_refresh)

    return TOKEN


def fetch_wordbomb(suffix: str, max_retries: int = 2):
    """
    Fetch word list from WordBomb dictionary endpoint.
    Auto-refresh token on:
      - 401/403
      - 200 but non-JSON
      - JSON decode failures
    """
    global TOKEN

    if not _load_tokens_from_disk():
        print("[API] No refresh token available. Check data/refresh_token.txt")
        return []

    if not suffix or not suffix.strip():
        return []

    from urllib.parse import quote

    s = (
        suffix.strip()
        .replace("–", "-")
        .replace("—", "-")
        .replace("−", "-")
        .replace("’", "'")
        .replace("‘", "'")
        .replace("`", "'")
        .lower()
    )
    if not s:
        return []

    base_urls = [
        "https://wordbomb.io/dictionary/search/game/en-US/",
        "https://server.wordbomb.io/dictionary/search/game/en-US/",
    ]

    headers = {
        "Authorization": f"Bearer {TOKEN}" if TOKEN else "",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "Referer": "https://wordbomb.io/",
        "Origin": "https://wordbomb.io",
        "Accept": "application/json, text/plain, */*",
        "Content-Type": "application/json",
    }

    def try_requests() -> requests.Response:
        last_resp: requests.Response | None = None

        for base in base_urls:
            url1 = base + quote(s, safe="")
            last_resp = requests.get(url1, headers=headers, timeout=8)
            if last_resp.status_code == 200:
                return last_resp

            last_resp = requests.get(base, headers=headers, params={"q": s}, timeout=8)
            if last_resp.status_code == 200:
                return last_resp

            last_resp = requests.get(base, headers=headers, params={"search": s}, timeout=8)
            if last_resp.status_code == 200:
                return last_resp

            last_resp = requests.post(base, headers=headers, json={"suffix": s}, timeout=8)
            if last_resp.status_code == 200:
                return last_resp

            last_resp = requests.post(base, headers=headers, json={"q": s}, timeout=8)
            if last_resp.status_code == 200:
                return last_resp

            last_resp = requests.post(base, headers=headers, json={"search": s}, timeout=8)
            if last_resp.status_code == 200:
                return last_resp

        assert last_resp is not None
        return last_resp

    # If token missing, refresh once up-front
    if not TOKEN:
        try:
            TOKEN = refresh_wordbomb_token()
            headers["Authorization"] = f"Bearer {TOKEN}"
        except Exception as e:
            print(f"[TOKEN] Initial token refresh failed: {e}")
            return []

    data = None

    for attempt in range(max_retries + 1):
        try:
            resp = try_requests()

            if resp.status_code in (401, 403):
                print(f"[TOKEN] Auth failed ({resp.status_code}). Refreshing token (attempt {attempt + 1}/{max_retries})...")
                TOKEN = refresh_wordbomb_token()
                headers["Authorization"] = f"Bearer {TOKEN}"
                continue

            if resp.status_code != 200:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:200]!r}")

            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "application/json" not in ctype:
                snippet = resp.text[:200]
                print(f"[API] 200 but non-JSON Content-Type={ctype!r}. Body starts: {snippet!r}")
                TOKEN = refresh_wordbomb_token()
                headers["Authorization"] = f"Bearer {TOKEN}"
                continue

            try:
                data = resp.json()
            except JSONDecodeError:
                snippet = resp.text[:200]
                print(f"[API] 200 but JSON decode failed. Body starts: {snippet!r}")
                TOKEN = refresh_wordbomb_token()
                headers["Authorization"] = f"Bearer {TOKEN}"
                continue

            break
        except Exception as e:
            print(f"[API] Request failed: {e}")
            if attempt >= max_retries:
                return []

    if data is None:
        return []

    if isinstance(data, list):
        return [str(w).upper() for w in data]

    if isinstance(data, dict):
        for k in ("words", "data", "result", "results"):
            if k in data and isinstance(data[k], list):
                return [str(w).upper() for w in data[k]]

    raise ValueError(f"Unexpected API format: {type(data).__name__}")
