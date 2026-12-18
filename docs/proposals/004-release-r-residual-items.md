# Proposal 004: Residual items from the Release R rev.4 / MRA 1.4.0 update (#99)

> **Status:** Partially implemented — R1 (dead-helper removal) and R5 (MRA version
> notes) merged as 097bb41 via PR #100 (2026-12-18). R2 needs a design decision
> first; R3 rides with the next release cut; R4 is recorded as a known limitation.
> Deferred follow-ups from PR #99 (merged 2026-12-17 as 95e008c).
> **Created:** 2026-12-17 · **Source:** the #99 review thread (maintainer + author
> leonunix) and post-merge verification on master (548 tests green, CI 3.11–3.14).

## Context

PR #99 landed the spec/data half of the split proposed in #96: MRA 1.4.0 reference
data, the Release R rev.4 properties for the distributed generator meter (0x02-0x8E),
the new FrequencyRegulation class (0x02-0xA7), 155 generated EPC names across 17
classes, and corrected decoder tables for the storage heater, rice cooker,
micromotion sensor and activity sensor. The three changes requested in review were
addressed before the merge (a68444a): 0x028E 0xE4 maps the no-data code to None, the
activity sensor keeps master behaviour on 0xE0 with separate getters for 0xE1/0xE2,
and the three-element decoder change is documented.

The items below are what the review and the author explicitly deferred, plus gaps
found during post-merge verification of the merged tree.

---

## R1 — Remove the dead `@deprecated` `_0155xx` decoder helpers

**File:** `pychonet/ElectricStorageHeater.py:43-135` · **Severity:** low (dead code) ·
**Confidence:** verified

### Problem

Deferred by agreement in #99 — reviewer: *"Removing them in a later cleanup would
avoid the duplication"*; author: *"will remove them in a later cleanup"*.

The module carries 19 legacy wrapper helpers (`_0155B3` … `_0155D3`, lines 43–135),
18 marked `@deprecated(reason="Scheduled for removal.")`. Verified 2026-12-17 on the
merged tree:

- **Zero references anywhere** — `grep -rn '_0155'` across `pychonet/`, `tests/` and
  the docs matches only the definitions themselves. `EPC_FUNCTIONS` (lines 141–163)
  uses the new Release R decoders directly (`_rated_power`, `_air_temperature`,
  `_stored_heat_temperature`, dict constants).
- **Two of them no longer match their table entries**, despite the review's "kept in
  sync" assessment: `_0155B8` returns `_int(payload)` while the table has
  `0xB8: _rated_power` (four rated powers), and `_0155C6` returns `_hh_mm(payload)`
  while the table has `0xC6: _int` (start hour 0x00–0x17). Harmless while dead, but
  a reason to remove rather than maintain.
- **One inconsistency in the set:** `_0155A0` (lines 64–65) is equally dead but is
  missing the `@deprecated` decorator its 18 siblings carry — likely an oversight
  when the decorators were added.

### Proposed fix

Delete lines 43–135 and the now-unused `from deprecated import deprecated` (line 1;
flake8 F401 would flag it otherwise). The `deprecated` dependency stays — 12 other
modules still use it.

```diff
-from deprecated import deprecated
-
 from pychonet.EchonetInstance import EchonetInstance
 ...
-# Static methods for ElectricStorageHeater
-@deprecated(reason="Scheduled for removal.")
-def _0155B3(payload):
-    return _int(payload)
-... (19 helpers, ~92 lines)
-
 class ElectricStorageHeater(EchonetInstance):
```

### Optional phase 2 — repo-wide audit (separate decision)

The same pattern exists repo-wide: 36 `@deprecated`-marked `_01xx` helpers across 5
modules. Spot checks (2026-12-17):

| Module | Deprecated `_01xx` helpers | Reference status |
|---|---|---|
| ElectricStorageHeater | 18 | all dead (this proposal) |
| HomeAirConditioner | 8 | not checked |
| HomeAirCleaner | 5 | `_0135E1`/`_0135A0`/`_0135C1` dead; `_0135C2`/`_0135C0` not checked |
| CeilingFan | 3 | `_013AF1`/`_013AF2`/`_013AFC` dead — but sibling `_013AF0` **is live** (`0xF0: _013AF0`, line 64) and is not deprecated |
| ElectricHeater | 2 | `_0142B1`/`_014294` dead |

CeilingFan shows a blanket sweep would be unsafe: a per-helper reference audit is
required before deleting anything else. Recommended as its own proposal after R1.

### Test / Risk

No test references the helpers (verified), so the full suite (548) plus `black
--check` and `flake8` on the file suffice. External callers of the private `_0155*`
names would break — they are underscore-private and already annotated "Scheduled for
removal"; a downstream grep of echonetlite_homeassistant (as
[001](001-bytes-edt-normalization.md) did) is optional caution.

---

## R2 — Activity amount sensor `0xE0`: list decoder for the level array

**File:** `pychonet/ActivityAmountSensor.py:22` · **Severity:** medium (meaningless
values on real multi-body devices) · **Confidence:** Appendix-verified (author's check
against Release R rev.4, English, 2025-09-26, pp. 3-65–3-66); design decision needed

### Problem

Deferred in #99 — author: *"0xE0 (activity amount level 1) is an array of those
levels, one byte per human body ID, up to 128 bytes, read with GetM. So `_int` is
therefore only meaningful for a single-entry array. I left it as on master, as you
asked; a list decoder could be a follow-up."*

The Appendix defines `0xE0` as an **array** of `DICT_31_8_LEVELS` values — one byte
per detected human body ID, up to 128 bytes (cf. `0xE1` max-IDs, e.g. `b"\x00\x80"`
= 128 in `tests/test_latest_specification.py:287`). The current decoder:

```python
0xE0: _int,  # Activity amount level 1 (decoded as before)
```

runs `int.from_bytes` over the whole EDT. For a legacy single-byte device that is
fine (`b"\x14"` → 20, pinned by `tests/test_activity_amount_sensor.py:89-91`), but a
real multi-body device reporting, say, `b"\x33\x35"` decodes to one meaningless
integer (13109) instead of two levels.

Note the existing architecture: the `getMessage`-based getters
(`getMeasuredActivityAmount`, lines 49–50) return the **raw EDT**; decoding happens
in `update()` via `EPC_FUNCTIONS`. A decoder change therefore affects `update()`
output only — the getter contract is untouched (and is proposal
[002](002-api-polish-items.md) P1 territory regardless).

### Options

- **(a) Shared list decoder.** New `_level_list` in `pychonet/lib/epc_functions.py`
  mapping each byte through `DICT_31_8_LEVELS` (lines 91–100), wired as `0xE0:
  _level_list`. Spec-faithful; breaks the single-byte expectations, so
  `tests/test_activity_amount_sensor.py:82-91` and
  `tests/test_latest_specification.py:298-300` need updating, and a downstream audit
  (echonetlite_homeassistant, as in 001) is advisable. Open sub-decision: unknown
  level bytes (0x00–0x30, 0x39–0xFF) → `None`, raw int, or "Invalid setting"? The
  repo's recent precedent (`_energy_count`, the three-element 0xE1 unit-code lists)
  is `None`.
- **(b) Length-aware decoder.** One byte → `_int` (legacy), N > 1 → list. Keeps the
  existing tests, but the return type then varies with EDT length — the same
  "caller can't tell what they'll get" ambiguity the #99 review rejected for
  `getActivityStatus()`. Not recommended.
- **(c) Keep `_int`, document the limitation.** Zero risk; the gap on multi-body
  devices remains. Acceptable only if no 0x002A hardware is expected downstream.

Recommendation: **(a)**, pending the unknown-byte decision.

### Test

Multi-byte fixture (e.g. `b"\x33\x35"` → `["level-3", "level-5"]`), an unknown-byte
case, and the legacy single-byte case per the chosen option; update the two pinned
tests above.

---

## R3 — CHANGES.txt entry and release-notes decision for #99

**File:** `CHANGES.txt:102` ("Unreleased (December 2026)") · **Severity:** low
(process) · **Confidence:** verified

### Problem

Requested in the #99 review — *"The behaviour-changes list in the description is
thorough, and I'd copy it into the release notes. The 0x98 decoder, the 0x89 fault
codes, and the rice cooker and storage heater value changes will all appear as
different sensor values in Home Assistant."* The merge landed without a CHANGES.txt
entry: the Unreleased section lists #94–#98 and the tooling items, but nothing for
#99.

Release-hygiene observation from the same check: `pyproject.toml` is at 2.8.2 and
CHANGES.txt carries a `v2.8.2, 20 Sep 2026` entry, but **no 2.8.2 git tag exists**
(local and origin; latest tag: 2.8.1). When the next release is cut, decide the
version — new device classes plus behaviour changes argue for a minor bump (2.9.0)
over 2.8.3.

### Proposed fix

Add to the Unreleased section (draft, condensed from the #99 description):

```text
                     -- Updated device objects and property tables to Release R rev.4 and
                     --   MRA 1.4.0 (#99)
                     -- Added FrequencyRegulation class (0x02-0xA7); added Release R rev.4
                     --   properties for DistributedGeneratorElectricEnergyMeter (0x02-0x8E):
                     --   AC/DC energy totals, half-hour histories, fixed-time readings,
                     --   tolerance classes
                     -- Behaviour changes visible downstream (e.g. Home Assistant):
                     --   superclass 0x98 (current date) decodes as YYYY:MM:DD for every
                     --   device (was hex); 0x89 recognises combined fault codes
                     --   0x03E9/0x03FF
                     --   ElectricStorageHeater: 0x30/0x31 operation values, fan
                     --   off/weak/strong, signed temperatures (out-of-range codes map to
                     --   None), 0xB8 four rated powers, 0xC6 integer start hour; PDC 2 on
                     --   two-byte time/temperature setters
                     --   RiceCooker: 0xB0 open/closed as 0x41/0x42, five 0xB1 states,
                     --   0xE5/0xE6 map 0x41 to "Removed"; reservation setters send PDC 2
                     --   MicromotionSensor: 0xB2/0xBC/0xBD setters send PDC 2
                     --   DistributedGeneratorElectricEnergyMeter: 0xE1/0xE3/0xE5
                     --   histories and 0xE6-0xE8 fixed-time readings decode to dicts
                     --   (were hex); no-data code 0xFFFFFFFE maps to None (0xE4
                     --   previously returned 4294967294)
                     --   0xE1 unit codes with unknown values return None instead of
                     --   "Invalid setting" (LowVoltageSmartElectricEnergyMeter,
                     --   WaterFlowMeter)
                     --   getSetProperties()/getGetProperties() return [] when the property
                     --   map is not cached (was KeyError)
```

### Risk

None — documentation only. Can ride with the next release cut.

---

## R4 — Hardware verification gap for the rewritten tables (known limitation)

**Confidence:** verified (no hardware run reported in #99; no 0x002A/0x0155 device
files in the bundled MRA)

### Problem

The 0x0155 (electric storage heater), 0x002A (activity amount sensor), 0x028E and
0x02A7 rewrites were validated against the MRA JSON and the Appendix PDF (Release R
rev.4, English, 2025-09-26 — the author's cross-check in #99), but neither the
reviewer nor the author ran them against real devices: *"I haven't run it against
hardware."* The bundled MRA also has no device files for `0x002A` or `0x0155`
(`pychonet/mraData/devices/`), so those two rewrites rest on the PDF reading alone.

### Proposed direction

Non-blocking; no code change. Record as a known limitation (optionally a line in the
next release notes). If any contributor has access to 0x0155/0x002A hardware —
storage heaters are common in Japanese installations, likely reachable via the
echonetlite_homeassistant community — a read-only smoke test of the getters would
close the loop.

---

## R5 — Vendored MRA version metadata is inconsistent

**Files:** `pychonet/mraData/README.md`, `pychonet/mraData/metaData.json` ·
**Severity:** low (docs/provenance) · **Confidence:** verified

### Problem

Three version claims disagree about the vendored reference data:

| Source | Claim |
|---|---|
| `mraData/README.md` (added in 0abb986) | "Release R data (V1.3.0, dated 2024-07-26)" |
| `mraData/metaData.json` | `dataVersion: 1.3.2`, `date: 2026-06-12` |
| #99 description | "Updated bundled MRA data to V1.4.0" — but #99 touched only 7 device/definition/superClass files, not `metaData.json` or the README |

Whichever is accurate, the provenance story is contradictory — and contributors and
LLM tools are the stated audience for `mraData` (its README: "the authoritative,
machine-readable source … when implementing or reviewing device classes").

### Related oddity (same folder)

The Appendix Release R rev.4 description of storage-heater `0xC2` says the
stored-heat-temperature range starts at `0xFF37` (-201), while the value table and
the change log say `0xFF38` (-200); the code follows the table
(`_stored_heat_temperature`, `pychonet/ElectricStorageHeater.py:24-28`). Suggest a
one-line comment recording the inconsistency and the decision so nobody "fixes" it
to -201 later; optionally query the consortium.

### Proposed fix

Docs-only: confirm the actual MRA release behind the current tree (consortium MRA
page), update `metaData.json` and the README to agree, and note which release
contributed the files #99 added.

---

## Out of scope

#96 (open PR, "Support ECHONET Lite 1.14 discovery and Release R rev.4 devices")
remains the tracker for the discovery/client half of the split — broadcast-assisted
discovery, TID matching, SetC batch semantics, udpserver/message-building changes.
Deliberately not covered here.

## Validation & commit strategy

- **R1:** one commit; full pytest (548), `black --check`, `flake8` on the touched
  file; optional downstream grep audit before merging.
- **R2:** blocked on the option decision; if approved, decoder + tests in one commit,
  downstream audit per the 001 pattern.
- **R3 / R5:** docs-only commits; R3 can ride with the next release cut.
- **R4:** no code; optionally a line in the next release notes.