"""API key disimpan di keyring sistem kalau tersedia.
Di Linux, kalau keyring (Secret Service / gnome-keyring) tidak ada,
fallback ke file lokal DATA/keys.json dengan mode 0600 — tidak pernah di DB.
"""
import json
import os
from pathlib import Path

import keyring

from config import DATA

SERVICE = "Klipku"


def _fallback_file() -> Path:
    return Path(DATA) / "keys.json"


def _fallback_get(provider: str):
    try:
        f = _fallback_file()
        if not f.exists():
            return None
        return json.loads(f.read_text(encoding="utf-8")).get(provider)
    except Exception:  # noqa: BLE001
        return None


def _fallback_set(provider: str, key: str):
    f = _fallback_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    try:
        if f.exists():
            data = json.loads(f.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        data = {}
    if key:
        data[provider] = key
    else:
        data.pop(provider, None)
    f.write_text(json.dumps(data), encoding="utf-8")
    try:
        os.chmod(f, 0o600)
    except Exception:  # noqa: BLE001
        pass


def get(provider: str):
    try:
        v = keyring.get_password(SERVICE, provider)
        if v:
            return v
    except Exception:  # noqa: BLE001
        pass
    return _fallback_get(provider)


def set_(provider: str, key: str):
    key = (key or "").strip()
    try:
        if key:
            keyring.set_password(SERVICE, provider, key)
        else:
            try:
                keyring.delete_password(SERVICE, provider)
            except Exception:  # noqa: BLE001
                pass
        try:
            _fallback_set(provider, "")
        except Exception:  # noqa: BLE001
            pass
        return
    except Exception:  # noqa: BLE001
        _fallback_set(provider, key)


def status(providers) -> dict:
    return {p: bool(get(p)) for p in providers}
