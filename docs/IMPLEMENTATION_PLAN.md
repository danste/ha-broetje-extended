# IWR/GTW-08 extension — findings and implementation plan

## Scope and evidence status

Goal: support the parameters and signals **actually present** on the owner's heating installation. This public report is a source/code inventory, **not a live-device inventory**. Installation-specific read results and HA reconciliation are kept separately under git-ignored `diagnostics/` and are intentionally not committed or published. No Modbus write was performed.

The bundled GTW-08 XLSX explicitly says information absent on the HMI will also be absent on the gateway; several entries have minimum-version qualifiers. Any register can additionally be unavailable because of board/zone topology. A conservative read-only bus inventory and HA reconciliation have been completed; their installation-specific results remain in ignored local diagnostics, not in this public report.

At analysis time, the fork's `origin/main` and `upstream/main` pointed to the same commit (`d5a46f6`); there were no pre-existing fork-specific code differences to reconcile.

## Source-level coverage

| Source / comparison | Count | Interpretation |
|---|---:|---|
| Secondary `register_map.csv` | 886 | 406 marked R, 480 marked R/W; 96 R/W entries marked implemented for writing, 384 marked read-only in integration. |
| Executable IWR register map, zones 1–12 | 1,418 | All 886 CSV keys plus 532 code-only definitions, including verified static diagnostics and bounded controls, 372 zone time-register definitions and 92 further generic read-only definitions; all are holding registers. Only `error_list` has no entity. The generated catalog currently marks 131 definitions `writable=True`; the smaller explicit policy and live zone-type gating determine actual HA controls. |
| Vendor XLSX candidates parsed for zones 1–12 | 1,575 | Includes complete zone bank expansion, schedule blocks, holiday timestamps, visible zone names, hybrid/backup banks and other sections. This is a **candidate** set, not observed availability. |
| XLSX-only and curated targets absent from code | 211 | Unverified or semantically unresolved source candidates across all 12 theoretical zones; this is not a count of features available on the owner's installation. |
| Combined read-only diagnostic targets | 1,626 | Deduplicated at register start address and word count. No broad undocumented address scan. |

The full per-register code/CSV comparison is in `register_coverage.csv`; XLSX/source-only targets are in `source_register_gaps.csv`. Both carry `device_availability=unverified` and contain no live values. `python tools/build_register_coverage.py` regenerates them. Some XLSX-only rows use generic keys (`xlsx_s<sheet>_<address>`); a meaningful name, scaling and board applicability require review before product implementation.

## Priority gaps and what already exists

| Priority | Feature | Existing support | Missing or uncertain |
|---|---|---|---|
| P0 (completed privately) | Bus/topology verification | Device/board, zone and hybrid-status registers in code; coordinator serializes its own requests. A read-only live inventory and private classification now exist. | Keep installation-specific availability and topology out of the public branch; repeat ambiguous reads when necessary. |
| P1 | Holiday mode | Per-zone holiday setpoints and control-mode enum already exist. Read-only date/time sensors now decode zone registers 971/974 (start/end) and 978 (temporary-mode end) as local device time. | The actual holiday workflow and active state are not implemented. Non-empty timestamp values still need confirmation against the appliance display. Holiday setpoint alone is not a full holiday mode. |
| P1 | Heating programs | Per-zone selected program at 688 already exists. Read-only daily sensors now decode three heating and one cooling program (seven days each) with unknown codes preserved rather than mislabelled. | Daily sensors are disabled by default to avoid 28 ten-word reads per zone on every poll. A compact, low-polling weekly UI and any editing workflow remain to be designed. No schedule writes. |
| P1 | Heating curves | Zone slope 674, footpoint 675 and night footpoint 676 are read as sensors; buffer slope exists as a number entity. | No zone slope/footpoint controls. Documentation's R/W flag alone is insufficient: prove presence, ranges, resolution and effects on the installed zone controller before enabling writes. |
| P1 | Domestic hot water | Comfort/reduced/holiday setpoints, bounded DP047/DP048 timing and DP120 hysteresis are controls; DHW enable and Eco/Comfort selections exist. Time-program daily reads are opt-in diagnostics. | Complete mode management and weekly schedule editing are missing. Anti-legionella, offsets and other installer settings remain read-only pending model-specific safety review. |
| P1 | Hybrid mode and energy prices | Instantaneous hybrid COP and threshold are read; one DHW Eco/Comfort select exists. Read-only diagnostics now cover available coarse mode, electricity/gas-or-oil prices, CO₂ factors, HP068 and primary-energy COP threshold in both banks. | Bank authority remains unproven: equal historical raw values in both banks do not establish which accepts an effective write. Compare read-only captures around an HMI edit using `tools/compare_hybrid_bank_captures.py`; even a matched bank still requires a separate controlled write verification. Precise price registers have a minimum-version qualifier and are not exposed where absent. |
| P1 | Bivalence / backup | The vendor GTW-08 spreadsheet maps register 487 (INT16, 0.01 °C) to HP000. Bounded HP000 and HP030 controls use pre-read and read-back; backup type and COP thresholds remain read-only. | Current bus/display agreement and some HMI steps are unverified. No live write has been tested. Other backup and COP parameters are not interchangeable with HP000. |
| P2 | Remaining readable signals | Additional scalar and opaque-block diagnostics are now represented by read-only sensors; only `error_list` lacks an entity in the executable map. | 211 source-only candidates across the full theoretical topology still require availability filtering and semantic review. Exclude absent boards/zones and unsafe commissioning parameters. |

### Existing safety/design issues to address before write expansion

- The integration contains an optional raw debug-write service that bypasses the register map; do not enable or use it for this project. A future release should narrow/remove this path or provide a stronger administrative boundary.
- `async_write_register` validates a `writable` flag and min/max but only logs a read-back mismatch. Future control work needs explicit validation of valid enum values, raw-width overflow, scale/step round-trips, active-zone/board availability, verification failure behavior and rate limits.
- Existing default polling is 120 seconds. Diagnostic reads must not reuse a running HA coordinator connection or change production polling; one external connection can still conflict with gateways allowing one client, so live probing starts small and stops on transport errors.
- The read-only HA entity-registry/recorder fallback can establish which existing entities have ever recorded a value. It cannot prove present-time Modbus availability or inspect registers not implemented as entities. Its detailed output belongs only in ignored `diagnostics/`.
- CSV `rw_spec` is a vendor access claim, not a safety classification. No bulk promotion of the 384 unimplemented R/W entries to controls.

## Ordered implementation milestones

1. **Reachability and private read-only inventory — completed.** The documented register candidates were probed conservatively through a single read-only connection while the Brötje HA entry was briefly paused with owner authorization. Raw responses and classification remain under ignored `diagnostics/`; HA was restored afterward. Repeat only ambiguous reads as needed.
2. **Reconcile installed topology — completed privately.** The observed bus responses were compared with integration definitions and HA entities. The resulting per-register matrix remains local. Repeat ambiguous readings at different operating states before treating a value as functionally confirmed; do not publish a raw dump.
3. **Implement verified read entities — current branch.** Static diagnostics cover DHW timing, backup and hybrid settings; HP058/094/095 additionally have bounded HA selects with display-formatted times. Zone time formats have read-only holiday/temporary-time sensors and opt-in daily program sensors. A further generic read-only diagnostic catalog covers documented scalar and opaque-block targets selected from the private inventory; safety-relevant and technical items are opt-in. See `ZONES_AND_PARAMETERS.md`. The daily decoder was checked against the private read-only capture, but non-empty holiday timestamps still need comparison with the local appliance display. Next: compact weekly representation and selective polling. No live writes.
4. **Design user-facing controls from evidence — narrow first pass implemented locally.** Ordinary room/DHW setpoints, zone operating mode, selected time program and DHW ECO/comfort now have an explicit allowlist, range/step checks, live zone-type and availability reads, pacing and mandatory read-back. The raw debug write service remains disabled. No write has been performed on the real appliance. Installer/protection parameters, heating curves, holiday timestamps, schedule blocks, backup-bank controls and hybrid prices still need individual bounds and effect review before any HA write control.
5. **Controlled write phase only after separate authorization.** Add only individually approved controls, with strict bounds, encoding checks, verification/recovery, safe defaults, tests and a private staging procedure. Never use raw debug-write as an implementation shortcut.
6. **Remaining source candidates.** Do not add every theoretical spreadsheet row; track unsupported or inactive features with explicit reasons. The appliance timestamp at register 350 uses a three-word decoder, confirmed only against the private read-only capture and still requiring display comparison.

## Read-only tool examples

```text
python tools/readonly_modbus_probe.py --catalog code --match holiday
python tools/readonly_modbus_probe.py --catalog all --match hybrid --max-probes 20
python tools/readonly_modbus_probe.py --execute --host <private-host> --unit-id <unit> --catalog code --match holiday --max-probes 8 --output diagnostics/holiday-<date>.json
```

The first two commands only print a plan. The third performs **read operations only**; supply the private connection details locally, never in committed files or shared logs. `--max-probes 0` removes the count cap and should only be used after the short batches and connection coexistence are verified.
