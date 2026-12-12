import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import time
from fastapi import HTTPException


def redact(text):
    text = re.sub(r'\b(?:gsk_[A-Za-z0-9_-]{12,}|gh[pousr]_[A-Za-z0-9_]{12,}|github_pat_[A-Za-z0-9_]{12,}|AKIA[A-Z0-9]{16}|sk-[A-Za-z0-9_-]{16,})\b', '[REDACTED_SECRET]', text)
    # Preserve the name, remove the literal credential. Do not mask getenv references.
    return re.sub(r'(?i)((?:password|api_key|auth_token|secret_key)\s*["\']?\s*[:=]\s*)["\']([^"\'\n]{4,})["\']', r'\1"[REDACTED_SECRET]"', text)


def redact_object(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_object(x) for x in value]
    if isinstance(value, dict):
        return {k: redact_object(v) for k, v in value.items()}
    return value


class Sessions:
    def __init__(self, store, secret_dir):
        self.store = store
        path = Path(secret_dir) / '.session-key'
        if not path.exists():
            try:
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, 'w') as f:
                    f.write(secrets.token_hex(32))
            except FileExistsError:
                pass
        self.secret = path.read_bytes()

    def create(self):
        wid = secrets.token_hex(16)
        expires = int(time.time()) + 86400 * 7
        with self.store.connection() as c:
            c.execute('INSERT INTO sessions(id,expires) VALUES(?,?)', (wid, expires))
        payload = base64.urlsafe_b64encode(json.dumps({'workspace': wid, 'exp': expires}).encode()).decode().rstrip('=')
        sig = hmac.new(self.secret, payload.encode(), hashlib.sha256).hexdigest()
        return f'{payload}.{sig}', wid

    def verify(self, header):
        try:
            if not header or not header.startswith('Bearer '):
                raise ValueError()
            token = header[7:]
            payload, sig = token.split('.')
            expected = hmac.new(self.secret, payload.encode(), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected, sig):
                raise ValueError()
            data = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)))
            if data['exp'] < time.time():
                raise ValueError()
            with self.store.connection() as c:
                record = c.execute('SELECT expires FROM sessions WHERE id=?', (data['workspace'],)).fetchone()
            if not record or record['expires'] < time.time():
                raise ValueError()
            return data['workspace']
        except Exception:
            raise HTTPException(401, 'A valid workspace session is required. Reconnect your workspace.', headers={'WWW-Authenticate': 'Bearer'})


class RateLimiter:
    def __init__(self):
        self.entries = {}

    def check(self, key, limit=30, window=60):
        t = time.monotonic()
        values = [x for x in self.entries.get(key, []) if t - x < window]
        if len(values) >= limit:
            raise HTTPException(429, 'Request budget exceeded. Please wait a minute.', headers={'Retry-After': '60'})
        values.append(t)
        if len(self.entries) > 10000:
            self.entries = {k: v for k, v in self.entries.items() if v and t - v[-1] < 3600}
        self.entries[key] = values
