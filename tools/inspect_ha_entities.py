"""Read existing Brötje entity status from HA's registry/recorder; no writes.

Run inside the Home Assistant container with stdout redirected to a private
file. Recorder state is historical evidence, not proof of current Modbus
availability. This script never opens a Modbus connection.
"""

import json
import sqlite3
import time
from pathlib import Path

CONFIG = Path("/config")
registry = json.loads((CONFIG / ".storage/core.entity_registry").read_text())
entities = [entry for entry in registry["data"]["entities"] if entry.get("platform") == "broetje_heating"]
db_path = (CONFIG / "home-assistant_v2.db").as_uri() + "?mode=ro"
db = sqlite3.connect(db_path, uri=True, timeout=5)
db.execute("PRAGMA query_only=ON")
results = []
for entry in entities:
    entity_id = entry["entity_id"]
    metadata = db.execute("SELECT metadata_id FROM states_meta WHERE entity_id=?", (entity_id,)).fetchone()
    state = None
    updated = None
    if metadata:
        latest = db.execute(
            "SELECT state, last_updated_ts FROM states WHERE metadata_id=? ORDER BY state_id DESC LIMIT 1",
            (metadata[0],),
        ).fetchone()
        if latest:
            state, updated = latest
    status = "missing" if state is None else (state if state in ("unknown", "unavailable") else "recorded_value")
    results.append(
        {
            "entity_id": entity_id,
            "unique_id": entry.get("unique_id"),
            "disabled_by": entry.get("disabled_by"),
            "recorder_status": status,
            "last_updated_ts": updated,
        }
    )
db.close()
print(json.dumps({"captured_at_ts": time.time(), "source": "ha_entity_registry_and_recorder_readonly", "entities": results}))
