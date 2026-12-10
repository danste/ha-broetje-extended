# Agent guidance — Brötje Home Assistant integration

## Purpose and scope

This fork extends the existing `broetje_heating` Home Assistant integration for an IWR/GTW-08-based hybrid heating system. The implementation target is **only signals and parameters verified on the owner's actual installation**, not every theoretically documented register. Keep upstream compatibility and support for ISR devices intact. Never infer that a documented register exists merely because a specification lists it or a read returns a sentinel value.

## Repository architecture

- `custom_components/broetje_heating/`: production Home Assistant integration. `config_flow.py` configures device type, zones, and polling; `coordinator.py` serializes Modbus operations, decodes values, and contains existing write paths; `sensor.py`, `binary_sensor.py`, `number.py`, `select.py`, and `climate.py` expose entities. `services.py` has raw debug read **and dangerous raw debug write** services.
- `custom_components/broetje_heating/devices/iwr.py`: GTW-08 static and dynamically generated zone register/entity definitions. Zone banks are separated by 512 addresses. `devices/isr.py` is a separate legacy device map.
- `devices/iwr_verified_reads.py` defines additional read-only DHW, backup and hybrid diagnostics. `devices/iwr_time_reads.py` defines zone holiday times and opt-in daily schedules. `iwr_time_formats.py` independently decodes six-byte CiA 301 device-local timestamps and 20-byte daily schedules; malformed or empty data must stay unavailable. The 28 day blocks per zone are disabled by default to limit polling load. No write encoder belongs in these modules.
- `custom_components/broetje_heating/register_map.csv`: 886-row secondary IWR register list. It does **not** contain all registers in the bundled source XLSX or all code-only definitions. Do not treat it as the sole source of truth.
- Bundled GTW-08 PDFs and XLSX: vendor source material. The XLSX contains additional holiday timing, schedule, hybrid-price, backup and other registers absent from both code and CSV. Byte counts in that source must be converted to Modbus word counts carefully; version qualifiers and semantics matter.
- `tools/readonly_modbus_probe.py`: standalone, standard-library-only, read-only Modbus TCP inventory tool. `tools/source_catalog.py` extracts candidate targets from the XLSX. `tools/build_register_coverage.py` produces the source-level matrices in `docs/`. `tools/analyze_probe.py` classifies private captures. `tools/inspect_ha_entities.py` and `tools/reconcile_ha_inventory.py` provide a read-only fallback using HA's entity registry/recorder; recorder values are historical, not live bus proof.

## Source-of-truth hierarchy

`devices/iwr_additional_reads.py` holds further documented read-only scalar and opaque-block diagnostics. Safety-relevant and technical entities are opt-in. It must not add writable controls.

1. Observed, repeatable read responses from this installation (recorded privately, with firmware/zone context).
2. Vendor register specification, including minimum firmware version, units, signedness, scaling and access flag.
3. Current integration's executable register/entity map.
4. Secondary CSV and README summaries.

An exception response, timeout, sentinel (`0xFF`, `0xFFFF`, `0xFFFFFFFF`) or implausible value is **not** proof of an available signal. A successful response proves readability, not that writing is safe. Distinguish appliance and backup/boiler register banks; similarly named parameters may not have identical effect.

## Safety rules

- **During this project phase, never write to the real heating system.** Do not call Modbus functions 05/06/15/16, existing write services, `async_write_register`, or any control entity against production hardware. No write-readback test on the live bus.
- Do not alter the production Home Assistant container, configuration, integration options, polling schedule, or running services. Development and tests stay in this checkout or local mocks.
- Use one Modbus TCP connection and one outstanding request at a time; pace requests, cap each batch, stop on transport errors, and avoid broad address sweeps or automatic retry storms. The gateway may limit clients and Home Assistant may be polling concurrently. Before a live inventory, establish that access will not disrupt existing control/monitoring; run small read-only batches first.
- If a second gateway connection is refused while HA has an established connection, stop direct probes. Do not silently disable HA polling, enable its raw debug service (which also enables writes), or change gateway connection limits. Arrange an explicitly approved maintenance procedure first.
- Keep probe default in plan-only mode. Use only function 03/04 and explicit bounded addresses from code/vendor documentation. Do not add a generic Modbus write feature to the diagnostic tool.
- Future writable entities require **separate explicit authorization** to perform live writes, proven documentation for the exact board/firmware, engineering-unit min/max, valid enum values, dependencies/interlocks, unit ID and register bank checks, step/precision validation, availability gating and rollback/recovery plan. Never expose raw unrestricted writes by default. Safety/commissioning controls (blocking inputs, backup type, legionella, protection limits) need extra scrutiny.

## Privacy and Git hygiene

- Do not commit or push private LAN addresses, SSH details, serial/article identifiers, live raw register dumps, device topology, installation-specific firmware/inventory, credentials, Home Assistant configuration or logs. `diagnostics/` is ignored for local live results; review `git diff --cached` before every commit/push.
- Public documentation should describe generic architecture, source-level coverage and unverified candidates only. Separate local observations from publishable work products. Do not publish a live inventory without the owner's explicit consent.
- Keep the development branch separate from `main`. Preserve upstream attribution and document any divergence.

## Development workflow

1. Regenerate source matrices with `python tools/build_register_coverage.py`; check that CSV addresses/counts agree with executable code and review XLSX-only candidates.
2. Probe only from a network location that can reach the gateway, using `--execute`, an explicit host/unit ID and a fresh path under ignored `diagnostics/`; start with a narrow `--match` and bounded `--max-probes`. Never assume a network timeout means the register does not exist.
3. Classify each result: readable and plausible, sentinel/no value, Modbus exception, or transport failure. Confirm active zones/boards first; skip absent subsystems. Reconcile results against both coverage matrices.
4. Implement supported read entities first, then separately design approved, documented safe controls. Keep the existing coordinator's locking, availability handling and device-specific maps; avoid gaps in batch reads.
5. Add focused tests for decoding, address/count selection, availability and safety boundaries. Run syntax/lint/HA validation where available. Do not test writes on production equipment.

## Priority order

1. Reliable discovery and read-only inventory of active zones, boards and hybrid subsystem.
2. Holiday mode including timestamps/setpoints and weekly heating programs.
3. Heating curves and warm-water modes/setpoints/schedules.
4. Hybrid mode, bivalence/backup thresholds, electricity and fossil-fuel prices.
5. Remaining readable signals on this installation, then individually reviewed controls.

See `docs/IMPLEMENTATION_PLAN.md` for current findings, verification status and sequencing.
