"""Small durable store. Every application record is scoped to its session workspace."""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
import uuid
from .security import redact_object


def now():
    return datetime.now(timezone.utc).isoformat()


def uid(prefix=''):
    return prefix + str(uuid.uuid4())


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as c:
            c.executescript('''
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS sessions (id TEXT PRIMARY KEY, expires REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS incidents (id TEXT PRIMARY KEY, workspace TEXT NOT NULL, payload TEXT NOT NULL, created TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS incidents_scope ON incidents(workspace, created);
            CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, workspace TEXT NOT NULL, payload TEXT NOT NULL, created TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS runs_scope ON runs(workspace, created);
            CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, workspace TEXT NOT NULL, payload TEXT NOT NULL, created TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS events_scope ON events(workspace, created);
            ''')

    @contextmanager
    def connection(self):
        c = sqlite3.connect(str(self.path), timeout=10)
        c.row_factory = sqlite3.Row
        c.execute('PRAGMA foreign_keys=ON')
        try:
            yield c
            c.commit()
        except Exception:
            c.rollback()
            raise
        finally:
            c.close()

    def save(self, table, workspace, item):
        assert table in {'incidents', 'runs', 'events'}
        item = redact_object(item)
        with self.connection() as c:
            exists = c.execute(f'SELECT workspace FROM {table} WHERE id=?', (item['id'],)).fetchone()
            if exists and exists['workspace'] != workspace:
                raise ValueError('Record belongs to another workspace')
            c.execute(f'INSERT INTO {table}(id,workspace,payload,created) VALUES(?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',
                      (item['id'], workspace, json.dumps(item), item['created_at']))
        return item

    def get(self, table, workspace, ident):
        assert table in {'incidents', 'runs', 'events'}
        with self.connection() as c:
            row = c.execute(f'SELECT payload FROM {table} WHERE id=? AND workspace=?', (ident, workspace)).fetchone()
        return json.loads(row['payload']) if row else None

    def list(self, table, workspace, limit=200):
        assert table in {'incidents', 'runs', 'events'}
        with self.connection() as c:
            rows = c.execute(f'SELECT payload FROM {table} WHERE workspace=? ORDER BY created DESC LIMIT ?', (workspace, limit)).fetchall()
        return [json.loads(r['payload']) for r in rows]

    def event(self, workspace, kind, title, detail='', **extra):
        return self.save('events', workspace, dict(id=uid('evt-'), created_at=now(), kind=kind, title=title, detail=detail, **extra))
