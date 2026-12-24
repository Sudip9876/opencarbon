import sqlite3

import pytest

from src.portal_store import WorkspaceStore


def test_workspace_permissions_and_history():
    db = sqlite3.connect(":memory:")
    owner = WorkspaceStore(db, "owner@example.com")
    editor = WorkspaceStore(db, "editor@example.com")
    viewer = WorkspaceStore(db, "viewer@example.com")
    outsider = WorkspaceStore(db, "other@example.com")
    workspace = owner.create({"name": "Example"})
    assert outsider.list_workspaces() == []
    with pytest.raises(PermissionError):
        outsider.load(workspace)
    owner.set_member(workspace, editor.identity, "editor")
    owner.set_member(workspace, viewer.identity, "viewer")
    editor.save(workspace, "activities", [{"activity": "Electricity"}])
    assert viewer.load(workspace)["activities"][0]["activity"] == "Electricity"
    with pytest.raises(PermissionError):
        viewer.save(workspace, "activities", [])
    with pytest.raises(PermissionError):
        editor.set_member(workspace, outsider.identity, "editor")
    owner.remove_member(workspace, editor.identity)
    with pytest.raises(PermissionError):
        editor.load(workspace)
    assert any(e["action"] == "Updated activities" for e in owner.history(workspace))
    db.close()


def test_workspace_storage_survives_reconnection(tmp_path):
    path = tmp_path / "workspace.sqlite"
    db = sqlite3.connect(path)
    store = WorkspaceStore(db, "owner@example.com")
    workspace = store.create({"name": "Example"})
    store.save(workspace, "scenarios", [{"name": "Plan", "reductions": {"Diesel": 10}}])
    db.close()
    db = sqlite3.connect(path)
    store = WorkspaceStore(db, "owner@example.com")
    assert store.load(workspace)["scenarios"][0]["name"] == "Plan"
    db.close()
