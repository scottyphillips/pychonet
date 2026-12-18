# AGENTS.md

Guidance for AI coding agents working in this repository.

## Project overview

`pychonet` is a Python library for interfacing with the **ECHONET Lite** protocol
(commonly used in Japan for smart-home devices: HVACs, lighting, EV chargers,
meters, water heaters, etc.). It is built on **asyncio** and requires
**Python >= 3.11** (tested on 3.11–3.14).

> ⚠️ **Maintenance mode.** The project is no longer under active feature
> development; community PRs are still welcomed. Keep changes minimal,
> focused, and consistent with existing patterns. Do not add new
> dependencies or restructure the codebase without a proposal (see below).

## Commands

A virtualenv exists at `venv/`. Note: its console scripts have stale shebangs
(the venv was moved), so **always invoke tools via `venv/bin/python -m ...`**
rather than `venv/bin/pytest`, `venv/bin/black`, etc.

```bash
# Run the full test suite (~548 tests, no network access required)
venv/bin/python -m pytest

# Run a single test file
venv/bin/python -m pytest tests/test_humidity_sensor.py

# Run a single test by name
venv/bin/python -m pytest -k test_decoder_converts_to_float_percent

# Lint (CI-blocking check: syntax errors and undefined names only)
venv/bin/python -m flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics

# Full lint with project config (max-complexity 25, ignores E501,W503,E203,D202,W504)
venv/bin/python -m flake8 .

# Formatting (black, line-length 88) — CI does not enforce, but keep code black-clean
venv/bin/python -m black pychonet
venv/bin/python -m black --check pychonet
```

Pytest config lives in `pyproject.toml` (`testpaths = ["tests"]`,
`pythonpath = ["."]`, `addopts = "-v"`). CI (`.github/workflows/tests.yml`)
runs the flake8 critical check plus `pytest` on Python 3.11–3.14 for every
push. Before finishing a task, run the full test suite and the critical flake8
check.

## Repository layout

```
pychonet/                 # the library package (shipped to PyPI)
  __init__.py             # public re-exports + Factory() device-class dispatcher
  echonetapiclient.py     # ECHONETAPIClient: request/response coordination, discovery,
                          #   notification callbacks, host/instance state
  EchonetInstance.py      # base class for all device classes (getMessage/setMessage/update)
  <DeviceClass>.py        # one CamelCase file per device class, e.g. HumiditySensor.py
  version.py              # single source of truth for __version__ (packaging reads it
                          #   dynamically via [tool.setuptools.dynamic])
  lib/
    const.py              # protocol constants (ENL_GETMAP, ENL_SETMAP, GET, SETC, ...)
    functions.py          # buildEchonetMsg / decodeEchonetMsg / preparePayload
    eojx.py               # EOJX_GROUP / EOJX_CLASS name tables (EOJ = group+class codes)
    epc.py                # EPC_CODE: EPC name tables keyed by EOJ group/class
    epc_mra.py            # GENERATED from mraData by bin/generate_epc_mra.py — do not edit
    epc_functions.py      # shared superclass EPC decoders (EPC_SUPER_FUNCTIONS, etc.)
    udpserver.py          # asyncio UDP server used for ECHONET traffic
  mraData/                # VENDORED reference data — see gotchas below
tests/                    # pytest suite, one test_<device>.py per device class
docs/
  API_REFERENCE.md        # full API documentation
  proposals/              # change-proposal process — see below
bin/
  generate_epc_mra.py     # regenerates pychonet/lib/epc_mra.py from mraData/
example_async.py          # root-level usage example
CHANGES.txt               # release changelog (append entries per release)
.flake8                   # flake8 config lives HERE, not in pyproject.toml
pyproject.toml            # build system, mypy, pytest, black, isort, coverage config
```

`build/`, `dist/`, `*.egg-info/`, `venv/`, and `__pycache__/` are gitignored
build artifacts — do not edit or commit them.

## Architecture & key patterns

- **Device classes** subclass `EchonetInstance`. Each one:
  - defines module-level **decoder functions** named `_<EOJGC><EOJCC><EPC>` in
    hex, e.g. `_0012E0` decodes EPC `0xE0` for class `0x00/0x12`. Decoders take
    raw `bytes` (EDT) and return a decoded value (int/float/dict/str).
  - registers them in a class-level `EPC_FUNCTIONS = {EPC: decoder}` dict.
    Shared superclass decoders live in `lib/epc_functions.py`.
  - sets `self._eojgc` / `self._eojcc` in `__init__` and calls
    `EchonetInstance.__init__(self, host, self._eojgc, self._eojcc, instance, api_connector)`.
- **`Factory()`** in `pychonet/__init__.py` maps `"eojgc-eojcc"` strings to
  classes. When adding a device class you must also register it there (and add
  its EOJ name to `lib/eojx.py` if missing).
- **Protocol model**: all property access uses EPC byte codes. `setMessage()` /
  set methods take **int** EDT values, not bytes. `update([EPCs])` requests and
  decodes via `EPC_FUNCTIONS`; it returns a dict keyed by EPC code (string
  keys), or `None` when the internal `_waiting` queue was busy (treat as
  cache-serve, not an error); raises `TimeoutError` if the device never
  responds. See `docs/API_REFERENCE.md` for the full contract.
- **Tests** use the stdlib `unittest` style (not pytest fixtures), with
  `unittest.IsolatedAsyncioTestCase` for async tests and a small
  `MockECHONETAPIClient` / `RecordingClient` class that serves cached state.
  Mirror an existing test file (e.g. `tests/test_humidity_sensor.py`) when
  adding tests. `tests/test_latest_specification.py` cross-checks the EPC
  tables in `lib/epc.py` against every device file in `mraData/devices/`.

## Proposal process (docs/proposals/)

Non-trivial or behavioural changes go through `docs/proposals/`: draft a
self-contained proposal document, get it reviewed/approved, then implement,
update the proposal's status in `docs/proposals/README.md`, and add a
`CHANGES.txt` entry. Proposal IDs are stable and never reused. Small
bug-fixes and doc corrections don't need one, but when in doubt, check
`docs/proposals/README.md` for open work (IDs 001–004 currently exist).

## Gotchas

- **`pychonet/mraData/` is intentional reference data — never delete it, never
  import it at runtime.** It is a vendored copy of the ECHONET Consortium's
  Machine Readable Appendix (MRA) v1.4.0. It is the authoritative source for
  EPC definitions, value ranges, and access rules when implementing or
  reviewing device classes — consult `mraData/devices/`, `superClass/`, and
  `definitions/` to verify decoder logic and EPC tables. It is excluded from
  the PyPI distribution (`[tool.setuptools] packages` lists only `pychonet`
  and `pychonet.lib`).
- `pychonet/lib/epc_mra.py` is **generated** by `bin/generate_epc_mra.py`
  from `mraData/` — edit the generator or the data, not the output.
- Flake8 reads only `.flake8` (not `pyproject.toml`). Don't move its settings.
- The venv was moved from another path; console-script shebangs are broken.
  Use `venv/bin/python -m <tool>` for everything.
- Formatting: black with line-length 88; isort with `profile = "black"` and
  `known_first_party = ["pychonet"]`. mypy is configured leniently
  (`pyproject.toml [tool.mypy]`) — don't "fix" it by adding strict settings.
- Releasing: version lives in `pychonet/version.py`; tagged releases publish
  to PyPI via Trusted Publishing (`.github/workflows/release.yml`). Agents
  shouldn't bump versions unless explicitly asked.
- Licensing is dual MIT/GPL (see `LICENSE-MIT`, `LICENSE-GPL`); the UDP server
  code derives from GPL-licensed `aio-udp-server`.