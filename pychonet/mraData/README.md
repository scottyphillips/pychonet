# mraData — ECHONET Lite Machine Readable Appendix (reference data)

**This directory is intentional. Do not delete it.**

It contains a vendored copy of the ECHONET Consortium's [Machine Readable
Appendix (MRA)](https://echonet.jp/spec_mra_rr3/) data Version 1.4.0
(`MRA_v1.4.0.zip`, Release R rev.3). The JSON content of all 94 files matches
that archive; only the formatting differs. The archive's own `metaData.json`
reports `dataVersion` 1.3.2, dated 2026-06-12, and is kept as supplied.

(C) 2021-2026 Kanagawa Institute of Technology, ECHONET Consortium

## Purpose

The MRA data is kept here **for the benefit of contributors and LLM-based
development tools**, not for runtime use:

- It is the authoritative, machine-readable source for EPC definitions,
  value ranges, data types, and access rules when implementing or
  reviewing device classes in `pychonet/` (e.g. checking what `0xE1`
  means for class `0x02/0x81`, or whether a property is Get/Set only).
- AI assistants working in this repository can consult it directly to
  verify decoder logic, EPC tables (`pychonet/lib/epc.py`), and new
  device-class implementations against the official specification data.

## Important notes

- **Nothing imports this data at runtime.** No module in the installed
  package reads `mraData`. Two development tools read it from a checkout:
  `bin/generate_epc_mra.py` copies the EPC names that `EPC_CODE` lacks into
  `pychonet/lib/epc_mra.py`, and `tests/test_latest_specification.py` checks
  that `EPC_CODE` names every EPC in `devices/`.
- The MRA names the illuminance sensor's file `devices/0x00D0.json`; its
  class code in the Appendix is `0x000D`.
- **It is intentionally excluded from the PyPI distribution.** Only
  `pychonet` and `pychonet.lib` are listed in `[tool.setuptools] packages`
  in `pyproject.toml`, and `MANIFEST.in` does not include this directory,
  so end users never download the 1.8 MB of JSON.
- Contents: `metaData.json` (version info), `definitions/`, `devices/`,
  `superClass/`, `nodeProfile/`, `MCRules/`.

If you are implementing a new device class or auditing an existing one,
start with the relevant file under `devices/` (named by EOJ code) and the
shared `superClass/` definitions.