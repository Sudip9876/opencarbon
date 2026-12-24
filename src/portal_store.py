"""Workspace storage. Every read and write is scoped to an authorised member."""
import json
import sqlite3
from functools import wraps
from datetime import datetime, timezone
from uuid import uuid4
from src.drive_storage import LOCK


def guarded(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with LOCK:
            return method(self, *args, **kwargs)
    return wrapped


def mutation(method):
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with LOCK:
            previous = self.db.serialize() if self.persist else None
            result = method(self, *args, **kwargs)
            if self.persist:
                try:
                    self.persist()
                except Exception as exc:
                    self.db.deserialize(previous)
                    raise RuntimeError("Drive save failed. Check the connection before retrying.") from exc
            return result
    return wrapped


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class WorkspaceStore:
    @guarded
    def __init__(self, connection, identity, persist=None):
        self.db = connection
        self.persist = persist
        self.db.row_factory = sqlite3.Row
        self.identity = identity
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS workspaces (
                id TEXT PRIMARY KEY, profile TEXT NOT NULL, activities TEXT NOT NULL DEFAULT '[]',
                scenarios TEXT NOT NULL DEFAULT '[]', factors TEXT NOT NULL DEFAULT '{}');
            CREATE TABLE IF NOT EXISTS members (
                workspace TEXT NOT NULL, email TEXT NOT NULL, role TEXT NOT NULL,
                PRIMARY KEY (workspace, email));
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, workspace TEXT NOT NULL,
                actor TEXT NOT NULL, action TEXT NOT NULL, timestamp TEXT NOT NULL);
        """)
        if "factors" not in {r["name"] for r in self.db.execute("PRAGMA table_info(workspaces)")}:
            self.db.execute("ALTER TABLE workspaces ADD COLUMN factors TEXT NOT NULL DEFAULT '{}'")
            self.db.commit()

    @guarded
    def role(self, workspace):
        row = self.db.execute("SELECT role FROM members WHERE workspace=? AND email=?",
                              (workspace, self.identity)).fetchone()
        return row["role"] if row else None

    def require(self, workspace, roles=("owner", "editor", "viewer")):
        if self.role(workspace) not in roles:
            raise PermissionError("Your account does not have access to this action.")

    def event(self, workspace, action):
        self.db.execute("INSERT INTO events(workspace,actor,action,timestamp) VALUES(?,?,?,?)",
                        (workspace, self.identity, action, now()))

    @guarded
    def list_workspaces(self):
        rows = self.db.execute("""SELECT w.id,w.profile,m.role FROM workspaces w
            JOIN members m ON w.id=m.workspace WHERE m.email=? ORDER BY w.rowid""",
                               (self.identity,)).fetchall()
        return [{"id": r["id"], "profile": json.loads(r["profile"]), "role": r["role"]} for r in rows]

    @mutation
    def create(self, profile):
        workspace = uuid4().hex
        with self.db:
            self.db.execute("INSERT INTO workspaces(id,profile) VALUES(?,?)", (workspace, json.dumps(profile)))
            self.db.execute("INSERT INTO members VALUES(?,?,?)", (workspace, self.identity, "owner"))
            self.event(workspace, "Workspace created")
        return workspace

    @guarded
    def load(self, workspace):
        self.require(workspace)
        row = self.db.execute("SELECT * FROM workspaces WHERE id=?", (workspace,)).fetchone()
        return {key: json.loads(row[key]) for key in ("profile", "activities", "scenarios", "factors")}

    @mutation
    def save(self, workspace, field, value):
        if field not in ("profile", "activities", "scenarios", "factors"):
            raise ValueError("Unknown workspace field")
        self.require(workspace, ("owner", "editor"))
        with self.db:
            self.db.execute(f"UPDATE workspaces SET {field}=? WHERE id=?", (json.dumps(value, allow_nan=False), workspace))
            self.event(workspace, f"Updated {field}")

    @guarded
    def members(self, workspace):
        self.require(workspace)
        return [dict(r) for r in self.db.execute("SELECT email,role FROM members WHERE workspace=? ORDER BY email", (workspace,))]

    @mutation
    def set_member(self, workspace, email, role):
        self.require(workspace, ("owner",))
        if role not in ("editor", "viewer") or email == self.identity:
            raise ValueError("Choose another email and an editor or viewer role.")
        existing = self.db.execute("SELECT role FROM members WHERE workspace=? AND email=?", (workspace, email)).fetchone()
        if existing and existing["role"] == "owner":
            raise ValueError("The owner cannot be changed here.")
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO members VALUES(?,?,?)", (workspace, email, role))
            self.event(workspace, f"Set {email} to {role}")

    @mutation
    def remove_member(self, workspace, email):
        self.require(workspace, ("owner",))
        if email == self.identity:
            raise ValueError("The owner cannot be removed here.")
        with self.db:
            self.db.execute("DELETE FROM members WHERE workspace=? AND email=? AND role!='owner'", (workspace, email))
            self.event(workspace, f"Removed {email}")

    @guarded
    def history(self, workspace):
        self.require(workspace)
        return [dict(r) for r in self.db.execute("SELECT timestamp,actor,action FROM events WHERE workspace=? ORDER BY id DESC LIMIT 100", (workspace,))]
