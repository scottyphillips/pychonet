# Proposal 001: Accept bytes EDT in `setMessage()` / `setMessages()`

> **Status:** Proposed — maintainer review positive; seeking a second opinion before implementation.
> **Created:** 2026-12-16 · **Source:** December 2026 codebase review session
> **Related:** [002](002-api-polish-items.md), [003](003-reliability-findings.md) — deliberately out of scope here.

> Purpose of this document: a self-contained brief for reviewing a proposed backward-compatible
> change to the pychonet write API. It includes the problem, verified evidence, the exact
> proposed edits, a compatibility audit of the downstream Home Assistant integration, and the
> open decisions. No repo access required.

---

## 1. Background

**pychonet** is a Python library (v2.8.2, maintenance mode) for the ECHONET Lite protocol used by
Japanese smart home devices (HVAC, lighting, EV chargers, meters, …). Built on asyncio,
Python 3.11–3.14 (3.9/3.10 support was dropped as EOL in commit `cf8af8f`, Dec 2026).

Relevant architecture:

| Layer | File(s) | Role |
|---|---|---|
| Codec | `pychonet/lib/functions.py` | `buildEchonetMsg()` / `decodeEchonetMsg()` — assembles packets as one large Python int, rendered via `bytearray.fromhex(format(int(message), "x"))` |
| Client | `pychonet/echonetapiclient.py` | `echonetMessage()` — TID allocation, per-host `_waiting` serialization, response correlation via `tid_data` |
| Base device | `pychonet/EchonetInstance.py` | `getMessage()`, `setMessage()`, `setMessages()`, `update()` |
| Devices | ~90 classes | Thin `EPC_FUNCTIONS` decode tables; **all writes go through `setMessage`/`setMessages`** (verified: zero direct `_api.echonetMessage` calls in device classes) |

**Downstream consumer:** `echonetlite_homeassistant` (Home Assistant integration,
`custom_components/echonetlite/`, manifest pins `pychonet==2.8.2` exactly).

---

## 2. The problem: the write API is asymmetric with the read API

The **read** side hands callers `bytes`:
- `decodeEchonetMsg()` stores incoming EDT as bytes (`functions.py:75`:
  `OPC["EDT"] = byte[edt_pointer:end_pointer]`)
- `getMessage()` returns raw bytes from state

The **write** side demands `int`. A consumer who reads a property and writes it back — natural in
a byte-oriented protocol — hits two defects:

### Failure A — cryptic crash in the codec (`lib/functions.py:146-157`)

```python
for values in data["OPC"]:
    message = (message << 8) + values["EPC"]
    if "PDC" in values:
        message = (message << 8) + values["PDC"]
        if values["PDC"] > 0:
            message = (message << 8 * values["PDC"]) + values["EDT"]  # int + bytes → TypeError
    ...
return bytearray.fromhex(format(int(message), "x"))
```

Verified empirically:
```
EDT=b'\x30'  →  TypeError: unsupported operand type(s) for +: 'int' and 'bytes'
EDT=0x30     →  works, wire bytes 1081000105ff010130016101800130
```
The library's own README previously documented the crashing form
(`setMessage(0x80, b'\x30')`); that was corrected in `cf8af8f`, but the trap remains for consumers.

### Failure B — silent wrong result in TID correlation (`echonetapiclient.py:410-416`)

```python
for opc_data in opc:
    if opc_data.get("EDT") is not None:
        if isinstance(opc_data["EDT"], int):          # bytes EDTs are never recorded
            tid_data[opc_data["EPC"]] = opc_data["EDT"].to_bytes(opc_data["PDC"], "big")
self._message_list[tx_tid] = tid_data
```

When the device's SETRES arrives, the receive handler checks `tid_data.get(epc) is None` and
counts a failure — so a **successful** device response is reported as failure (`setMessage`
returns `False`). Failure A usually crashes first, but any path bypassing the codec (e.g. `PDC=0`
with EDT present) lands here instead: silent wrong-result, worse than a crash for automation
(retries, error states for commands that actually worked).

### Ecosystem evidence the trap is real

The HA integration already works around it by hand — `connectors.py:417-419`:
```python
acknowledged = await self._instance.setMessage(
    0xF3, int.from_bytes(payload, "big"), pdc=27
)
```
Consumers are writing per-call-site conversions; the library should own this.

---

## 3. Compatibility audit of `echonetlite_homeassistant`

All **18** `setMessage`/`setMessages` call sites inspected:

| Call site(s) | EDT source | Type |
|---|---|---|
| `cover.py:156,161,166,178,183` | literals `0x41/0x42/0x43`, `0`, `180` | int |
| `cover.py:173` | `kwargs[ATTR_POSITION]` (HA schema delivers int; cached as `int(...)` next line) | int |
| `cover.py:191` | `math.ceil(...)` | int |
| `number.py:127` | `int(value + self._as_zero)` | int |
| `connectors.py:417` | `int.from_bytes(payload, "big")` | int (manual workaround) |
| `select.py:171` | `_swap_dict(EPC_FUNCTIONS[...])` / user options | int (spec value maps) |
| `sensor.py:526` | `int(val[0]) * 256 + int(val[1])` | int |
| `sensor.py:536` | explicit `int(value)` | int |
| `switch.py:228,237,243` | `SWITCH_POWER["on"]` → `ENL_ON` **imported from pychonet** (`const.py` = `0x30`); config-derived on/off maps | int |
| `time.py:104` | `h * 256 + m` with `int(...)` casts | int |

Additionally:
- **Zero** bytes-EDT call sites anywhere in the integration.
- **Zero** dependence on the `TypeError`: the only `except (ValueError, TypeError)`
  (`connectors.py:407`) wraps Sharp payload *construction*, not the SET call.
- The manifest's exact pin (`pychonet==2.8.2`) means nothing reaches the integration until the
  pin is deliberately bumped — a review window by design.

---

## 4. Proposed change

### Design decisions

1. **Normalize at the public boundary** (`setMessage`/`setMessages` in `EchonetInstance.py`),
   not in the codec. One change fixes both Failure A (normalized value is an int) and Failure B
   (`isinstance(int)` now matches, so correlation records it). `buildEchonetMsg` and
   `echonetMessage` stay untouched.
2. **Strict length rule:** bytes EDT must be exactly `PDC` bytes, else `ValueError`. Without the
   guard, an oversized value would normalize and emit a **corrupt packet** (verified: `b'\x30\x41'`
   with `PDC=1` → the extra byte would be parsed as the next EPC; the correlation path raises
   `OverflowError: int too big to convert`). Today that input fails safely with `TypeError`; the
   guard keeps it failing safely, with a clearer message.
3. **Non-bytes types pass through untouched** — this is what makes the change strictly additive.
4. **`setMessages` copies dicts** (`{**values, ...}`) rather than mutating caller data. Entries
   with EDT but no PDC pass through unnormalized (keeps today's exact behavior for that
   degenerate shape).

### Exact edits

**4a. New module-level helper in `pychonet/EchonetInstance.py`** (after `call_epc_function`):

```python
def _normalize_edt(edt: Any, pdc: int) -> Any:
    """Normalize a write EDT to int for the message codec.

    buildEchonetMsg assembles packets with integer arithmetic and
    echonetMessage only records int EDTs for TID correlation, so a
    bytes/bytearray EDT would either crash encoding with a cryptic
    TypeError or be silently dropped from correlation (making a
    successful device response count as a failure). Accept bytes at
    the public write boundary and convert here.

    Any non-bytes value is returned unchanged, preserving existing
    behaviour for all current callers. bytes/bytearray must match pdc
    exactly: an oversized value cannot be represented in PDC bytes and
    would corrupt the wire packet, so it is rejected here instead.

    Args:
        edt: EDT data as int, bytes, or bytearray
        pdc: Property Data Count the EDT length must match

    Returns:
        edt unchanged if not bytes-like, otherwise its int value

    Raises:
        ValueError: If edt is bytes/bytearray whose length != pdc
    """
    if isinstance(edt, (bytes, bytearray)):
        if len(edt) != pdc:
            raise ValueError(f"EDT length {len(edt)} does not match PDC {pdc}")
        return int.from_bytes(edt, "big")
    return edt
```

**4b. `setMessage`** — current body (lines 120-137):

```python
    async def setMessage(self, epc: int, edt: Any, pdc: int = 1) -> bool:
        opc = [{"EPC": epc, "PDC": pdc, "EDT": edt}]
        response = await self._api.echonetMessage(
            self._host, self._eojgc, self._eojcc, self._eojci, SETC, opc
        )
        if not response:
            return False
        return True
```

becomes (docstring extended with the bytes acceptance + Raises section):

```python
        opc = [{"EPC": epc, "PDC": pdc, "EDT": _normalize_edt(edt, pdc)}]
        # ... remainder unchanged ...
```

**4c. `setMessages`** — current body (lines 148-162):

```python
        response = await self._api.echonetMessage(
            self._host, self._eojgc, self._eojcc, self._eojci, SETC, opc
        )
```

becomes:

```python
        normalized_opc = []
        for values in opc:
            # Entries without PDC keep today's exact behaviour (no codec
            # data is sent for them, and correlation skips non-int EDTs).
            if "EDT" in values and "PDC" in values:
                values = {
                    **values,
                    "EDT": _normalize_edt(values["EDT"], values["PDC"]),
                }
            normalized_opc.append(values)
        response = await self._api.echonetMessage(
            self._host, self._eojgc, self._eojcc, self._eojci, SETC, normalized_opc
        )
```

**4d. Wire-level identity, verified:**

```
int 0x30          → 1081000105ff010130016101800130
b'\x30' normalized → 1081000105ff010130016101800130   ← IDENTICAL
```

**4e. Docs:** README comment becomes
`# Set a single EPC (EDT: int, or bytes/bytearray of exactly PDC length)`; CHANGES.txt Unreleased
gains an entry describing the acceptance + ValueError contract.

### Test plan — new file `tests/test_echonet_instance.py` (~16 tests, repo conventions:
`unittest`, `IsolatedAsyncioTestCase`, descriptive docstrings)

- `_normalize_edt` in isolation: int unchanged; bytes/bytearray → int; big-endian multi-byte;
  empty bytes/PDC-0; longer-than-PDC and shorter-than-PDC raise `ValueError`; str/float/None
  pass through.
- Boundary via capturing stub API: int path produces the identical opc list to today; bytes EDT
  normalized before send; normalized-vs-int produce identical `buildEchonetMsg` output;
  length-mismatch raises **before anything is sent** (captured list stays empty); `setMessages`
  normalizes mixed entries; caller's dicts are not mutated; EDT-without-PDC entries pass through
  unchanged.

Full suite re-runs before commit: 538 existing tests (all green on Python 3.14) + ~16 new.

---

## 5. Behaviour-change analysis (strict additivity)

The `isinstance(edt, (bytes, bytearray))` branch fires **only** for bytes-like input, which
**always raises today**. Therefore no currently-working call can observe a difference:

| Input today | Today | After |
|---|---|---|
| `int` | works | byte-identical path, identical wire bytes, identical return |
| `bytes`/`bytearray` (len == PDC) | `TypeError` crash | works |
| `bytes` (len != PDC) | `TypeError` crash | clear `ValueError`, nothing sent |
| `float`/`str`/`None`/etc. | crash or pass-through | untouched |

**One flagged exception (degenerate):** `setMessage(epc, b"", pdc=0)` — today sends but reports
`False` (empty bytes never recorded for correlation, so a successful device SETRES counts as
failure). After: correctly reports `True` on device ACK. A wrong-result being corrected, not a
right one broken. *Optional alternative:* restrict normalization to `len(edt) > 0` so empty
bytes pass through untouched (zero exceptions to strict additivity, one extra condition).

---

## 6. Explicit non-goals

- **No codec changes** (`buildEchonetMsg`, `echonetMessage` stay strict). A hypothetical direct
  low-level `echonetMessage` caller passing bytes still gets today's `TypeError`. Verified no
  device class or HA call site does this.
- **No int range validation** — int inputs keep today's exact behavior, quirks included
  (validating them would break strict additivity for currently-silent corruption cases).
- **No changes to `echonetlite_homeassistant`** — protected by the exact version pin.

---

## 7. Related work (separate proposals)

The same codebase review produced two companion documents in this folder:

- [002-api-polish-items.md](002-api-polish-items.md) — small, independently approvable fixes
  (getMessage contract, import placement, private-attribute use in example scripts).
- [003-reliability-findings.md](003-reliability-findings.md) — deeper findings parked for later
  (dead getIdentificationNumber(), silent callback exceptions in udpserver, CI/tooling gaps).

They are deliberately **not** part of this proposal's scope or approval.

---

## 8. Open decisions

1. **Guard strictness:** exact `len(edt) == pdc` (proposed) vs permissive (raise only when
   `len(edt) > pdc`, silently treat shorter bytes as leading-zero-padded — which also works
   end-to-end today)?
2. **Degenerate `pdc=0` empty-bytes case:** accept the `False`→`True` correction, or add the
   `len(edt) > 0` restriction for zero exceptions to strict additivity?
3. **Companion scope:** ship the items in [002](002-api-polish-items.md) alongside, separately,
   or not at all?
4. **Codec defense-in-depth:** should `echonetMessage` correlation also accept bytes EDTs (for
   direct low-level callers), or keep the boundary as the single enforcement point?
5. **Release hygiene:** entries land under CHANGES.txt "Unreleased"; version bump at release —
   agree?

---

## 9. Validation checklist (pre-commit)

- [ ] Full pytest run: 538 existing + ~16 new, on Python 3.14
- [ ] `black --check` and `flake8` clean on touched files
- [ ] Wire-identity demo re-run (bytes-normalized vs int packet equality)
- [ ] Two commits: ① EDT normalization + tests + docs, ② polish items (if approved — see 002)