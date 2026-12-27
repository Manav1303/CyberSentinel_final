"""Google Identity Services verification. Cache only public signing certificates."""
from threading import Lock
from time import monotonic

from fastapi import HTTPException
from google.auth import exceptions
from google.auth.transport.requests import Request
from google.oauth2.id_token import verify_oauth2_token

_lock = Lock()
_certs = {}


def _public_keys(url, method="GET"):
    with _lock:
        now = monotonic()
        saved = _certs.get(url)
        if saved and saved[0] > now:
            return saved[1]
        response = Request()(url, method=method, timeout=5)
        if response.status == 200:
            _certs[url] = (now + 300, response)
        return response


def verify_subject(token: str, client_id: str | None) -> str:
    if not client_id or len(token) > 8192 or token.count(".") != 2:
        raise HTTPException(401, "Invalid Google sign-in.")
    try:
        claims = verify_oauth2_token(token, _public_keys, audience=client_id)
    except exceptions.TransportError:
        raise HTTPException(503, "Google verification unavailable.") from None
    except (ValueError, TypeError, KeyError, exceptions.GoogleAuthError):
        raise HTTPException(401, "Invalid Google sign-in.") from None
    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject or claims.get("aud") != client_id:
        raise HTTPException(401, "Invalid Google identity.")
    return subject
