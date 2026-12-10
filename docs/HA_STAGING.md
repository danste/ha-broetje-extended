# Home Assistant staging and comparison

This development branch builds an installable **read-only preview**. All Modbus
write methods reject calls before connecting to the gateway; the raw debug
write service is not registered. Existing number, select and climate entities
may still be visible, but their write actions intentionally fail in this
preview. New diagnostic entities are sensors only.

## Parallel installation?

The upstream integration and this fork both use the same Home Assistant domain,
`broetje_heating`. They cannot coexist as two independent installations in one
HA configuration: installing the fork replaces the files loaded for that
domain. A second config entry in the same domain would also use this same code.
Renaming the fork to another domain would make its entities separate, but would
create a second Modbus TCP client. Do not run two live clients against a gateway
whose connection concurrency has not been demonstrated. For this installation,
the safe comparison is a **before/after swap using the same config entry**.

## Build and validate locally

From the repository root:

```text
python -m unittest discover -s tests -v
python tools/build_ha_package.py
```

The second command produces `dist/broetje-heating-0.4.16b1.zip` with exactly
`custom_components/broetje_heating/` inside. `dist/` and private `diagnostics/`
are git-ignored; no connection details or bus capture enter the archive.
Check the SHA-256 printed by the builder before installation.

## Later installation procedure (not performed by this branch)

1. Make a Home Assistant backup and preserve the current
   `config/custom_components/broetje_heating/` directory separately. Record the
   current entity list/status for comparison. The existing private read-only
   registry/recorder inspector in `tools/inspect_ha_entities.py` can do that;
   its output must remain in ignored `diagnostics/`.
2. Stop Home Assistant or schedule a maintenance window. Extract the archive
   into the HA configuration directory so that its `custom_components` folder
   overlays the existing one. Do **not** create a second Brötje config entry.
   Restart Home Assistant. The existing entry and unique IDs should be reused.
3. Check the integration log for import/setup errors, then inspect representative
   temperatures, DHW, hybrid and zone values. Enable opt-in critical sensors
   individually, not all schedule blocks at once. Do not call number, select,
   climate or debug write actions; the preview also rejects them in code.
4. Compare the newly registered and unavailable entities with the preserved
   baseline. A `unavailable` result may mean a sentinel, an inactive subsystem,
   or a read error; it is not proof of a defective implementation.

   With two private snapshots from the registry/recorder inspector, run:

   ```text
   python tools/compare_ha_snapshots.py --before diagnostics/ha-before.json --after diagnostics/ha-after.json --output diagnostics/ha-staging-diff.csv
   ```

   The comparison file stays private under ignored `diagnostics/`.
5. To roll back, restore the saved integration directory and restart HA. Do not
   delete the existing config entry or its entity registry entries.

Do not let HACS update the original integration during this manual test, since
that could overwrite the preview files. A separate HA test instance can be used
for UI testing only when it has a replay/simulated Modbus source or verified
independent gateway access.
