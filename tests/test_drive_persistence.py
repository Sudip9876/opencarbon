import sqlite3

import pytest

from src.portal_store import WorkspaceStore


def test_persistence_callback_and_failure_rollback():
    connection = sqlite3.connect(":memory:")
    snapshots = []
    store = WorkspaceStore(connection, "owner@example.com",
                           lambda: snapshots.append(connection.serialize()))
    workspace = store.create({"name": "Example"})
    assert len(snapshots) == 1

    def unavailable():
        raise OSError("offline")

    store.persist = unavailable
    with pytest.raises(RuntimeError, match="Drive save failed"):
        store.save(workspace, "activities", [{"quantity": 10}])
    assert store.load(workspace)["activities"] == []
    restored = sqlite3.connect(":memory:")
    restored.deserialize(snapshots[0])
    assert WorkspaceStore(restored, "owner@example.com").load(workspace)["profile"]["name"] == "Example"
    restored.close()
    connection.close()
