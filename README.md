# Brötje Home Assistant integration — installation-focused fork

🇩🇪 [Deutsche Version](README.de.md)

[![HACS custom integration](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://www.hacs.xyz/)

> **Fork, not the original project.** This repository is based on [Henry Wiechert's `ha-broetje`](https://github.com/henrywiechert/ha-broetje). The original integration, its history, and its MIT license remain credited. This fork is being adapted primarily for a **Brötje BLW Split 6–16 C** system with **BLWSI1116OHC indoor unit, AWHP 11 TR-2 outdoor unit, and IWR/GTW-08 Modbus gateway**. It is not an official Brötje integration.

## Compatibility and verification

| Hardware or interface | Status in this fork |
| --- | --- |
| BLWSI1116OHC + AWHP 11 TR-2 via IWR/GTW-08 | Primary development target. Display menus, manufacturer documentation and read-only register observations have been compared. The owner has used an earlier fork version in Home Assistant; this branch version and live writes remain unvalidated. |
| Other Brötje systems using IWR/GTW-08 | Register definitions and setup paths remain, but this fork has **not** revalidated their availability, limits or behavior. Do not treat a listed register as proof of support on another appliance. |
| ISR Plus systems | The inherited ISR code path remains. This fork has not retested the original author's ISR model list. |

The original project lists additional tested models; those are **upstream reports, not tests of this fork**. See its [README](https://github.com/henrywiechert/ha-broetje#readme) for that history. The applicable manufacturer document for the primary target is the [BLW Split 6–16 C installation manual](https://polo.broetje.de/pdf/not-7685648-08.pdf). No private serial numbers, network details or room layout are part of this repository.

## What this fork changes

- Detects active IWR zones using both zone type and function. Normal automatic setup presents only active circuits; manual selection of the 12 technically possible zones remains available for exceptional cases.
- Lets you give each selected zone an installation-local name during setup or later in integration options. Home Assistant also shows its detected function, such as a direct heating circuit, mixing circuit or domestic-hot-water tank.
- Creates only type-appropriate, readable entities in a fresh IWR setup. Unmapped enum values, missing first-poll values and unrelated zone register families are omitted. A temporary read error may require reloading the integration to rediscover a value.
- Adds read-only diagnostics and explanations for all created IWR entities. An [optional dashboard card](docs/HA_PARAMETER_CARD.de.md) keeps explanations and write warnings visible; Home Assistant's standard entity list does not display them permanently.
- Exposes a **small, reviewed set** of IWR `number`/`select` controls for room and hot-water setpoints, operating mode, time-program selection, DHW ECO/comfort, HP000 bivalence temperature, quiet-mode level and times, and documented night, flow, DHW timing/hysteresis and backup-stage limits. Most installer, protection and scheduling parameters remain read-only. **No live write test on the owner's heating system has been performed.**

A successful Modbus read establishes readability, not that remote writing is safe. For model-specific documented ranges and unresolved limits, see [parameter ranges](docs/IWR_EHC04_PARAMETER_RANGES.de.md). The [write-release plan](docs/WRITE_RELEASE_PLAN.de.md) lists the exact missing evidence for remaining controls. The [zone and parameter overview](docs/ZONES_AND_PARAMETERS.md) explains the register coverage; [HA parameter card instructions](docs/HA_PARAMETER_CARD.de.md) explain the controls and descriptions.

## Installation and setup

This fork uses the same Home Assistant integration domain, `broetje_heating`, as upstream. **Do not install upstream and this fork as separate live integrations for the same gateway.** HACS uses the default `main` branch unless a release is selected; development-branch changes become available there only after they are merged. The installed integration version is defined in its manifest.

1. In HACS, add `https://github.com/danste/ha-broetje-extended` as a custom **Integration** repository and install it. Alternatively, copy the version-controlled `custom_components/broetje_heating` directory into your Home Assistant configuration.
2. Restart Home Assistant and add **Brötje Heating Systems** under **Settings → Devices & services**.
3. Select **IWR/GTW-08**, enter the gateway connection details and choose **autodetect zones**. Review the active circuits; use manual selection only if detection cannot identify them reliably.
4. Optionally enter local names for those circuits. They are stored in Home Assistant's configuration, not in this Git repository. The same names can be changed later under the integration's **Configure → Name zones** option.
5. Review the created entities before using any control. If a valid value was omitted after a temporary read failure, reload the integration after connectivity is restored.

The [staging guide](docs/HA_STAGING.de.md) describes the development workflow. The integration currently depends on Home Assistant and `pymodbus>=3.11.0`; its manifest specifies the installed version.

## Origin, changes and license

The **original integration** was created by [Henry Wiechert](https://github.com/henrywiechert/ha-broetje). This fork retains its code and Git history while adding installation-focused IWR discovery, filtering, diagnostics, descriptions and narrowly guarded controls. The original author's model-test claims are deliberately not repeated as claims about this fork. Thanks also to the original project's contributors, including [@der-seemann](https://github.com/der-seemann).

The code remains under the [MIT license](LICENSE). Its copyright and permission notice are retained. This project is not affiliated with or endorsed by Brötje.
