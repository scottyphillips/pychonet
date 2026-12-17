# Proposal 003: Reliability findings (direction-level)

> **Status:** Proposed — findings from the December 2026 codebase review, recorded with proposed
> directions. Unlike [001](001-bytes-edt-normalization.md) and [002](002-api-polish-items.md),
> these are **not yet fully specced**: each needs a design decision before implementation.
> **Created:** 2026-12-16

---

## Finding 1 — `EchonetInstance.getIdentificationNumber()` is dead, broken code

**File:** `pychonet/EchonetInstance.py:310-321` · **Severity:** low (dead code) · **Confidence:** verified

```python
    async def getIdentificationNumber(self) -> Optional[Any]:  # EPC 0x83
        await self._api.getIdentificationNumber(            # ← client method is
            self._host, self._eojgc, self._eojcc, self._eojci   #   getIdentificationInformation()
        )                                                    #   → AttributeError
        return self._api._status[self._host]["instances"][   # ← attribute is _state
            self._eojgc][self._eojcc][self._eojci][ENL_UID]     #   → AttributeError
```

Two independent defects guarantee an `AttributeError` on any call. Evidence gathered 2026-12-16:

- **No callers in pychonet**: device classes that need EPC 0x83 use `getMessage(0x83)` instead —
  and two of them (`StorageBattery.py:150`, `ElectricVehicleChargerDischarger.py:204`) define
  their own *working* `getIdentificationNumber()` override with exactly that pattern, shadowing
  the broken base method for those classes only.
- **Zero usage in `echonetlite_homeassistant`** (grep for `getIdentification*` returns nothing).
- **Zero test references** — the method has never been exercised.

### Proposed fix options

- **(a) Recommended — delegate like the sibling getters:** `return await self.update(ENL_UID)`.
  Matches the docstring's documented contract ("Identification number as a string" — decoded via
  `EPC_SUPER_FUNCTIONS[0x83]`), consistent with `getManufacturer`/`getInstantaneousPower` etc.,
  trivially testable.
- **(b) Minimal rename:** call `getIdentificationInformation()` and read `_state`. Preserves the
  original design (requests UID+manufacturer EPCs, returns only UID) but keeps an odd API.
- **(c) Deprecate:** if external usage stays at zero, mark `@deprecated` (the repo already
  depends on the `deprecated` package) pointing to `update(ENL_UID)` / `getMessage(0x83)`.

**Follow-up observation:** the two device-class overrides return *raw bytes* (`getMessage(0x83)`)
while the base docstring promises a *string*. Whichever option is chosen, reconcile the overrides
in the same pass (or file a note) so the contract is consistent across classes.

---

## Finding 2 — Subscriber/callback exceptions vanish silently

**File:** `pychonet/lib/udpserver.py:218-219` (with `echonetapiclient.py:236-258`) ·
**Severity:** medium (debuggability) · **Confidence:** verified by inspection

```python
    def _notify_subscribers(self, data, addr):
        self._run_future(*(fut(data, addr) for fut in self._subscribers.values()))
```

Each notification spawns a task per subscriber. `ECHONETAPIClient.echonetMessageReceived` awaits
user callbacks (`update_func(isPush)` etc.) — if one raises, the exception is never retrieved:
the event loop only logs "Task exception was never retrieved" at GC time, and one bad callback
fails silently for that packet. Confirmed 2026-12-16: **no test file references `udpserver` /
`UDPServer` at all**, so none of this is exercised today.

### Proposed direction (needs design decisions)

- Wrap per-subscriber dispatch in try/except with `logger.exception` so failures are loud and
  attributed to the right callback.
- Decide isolation semantics: one raising callback should not prevent the others from being
  notified. (Today each subscriber is already a separate task — isolation exists but is
  invisible.)
- Cleanup opportunity while in the file: the subscriber registry keys on `id(fut)`
  (`udpserver.py:97-101`) — odd naming for what are plain callables.
- A small test suite for the send/recv loops would de-risk all of the above (see Finding 3).

---

## Finding 3 — CI / tooling gaps

**Files:** `.github/workflows/flake8.yml`, `pyproject.toml` · **Severity:** low

Current CI (post-`cf8af8f`: matrix 3.11–3.14) gates on flake8 `E9,F63,F7,F82` and runs pytest,
but:

- **black is configured, never enforced** — add a `black --check` step (currently clean:
  79 files unchanged).
- **mypy is configured, never enforced** — the config is deliberately lenient (many disabled
  error codes); enforcing as-is would add little. Decide: tighten the config then enforce, or
  drop mypy from the dev extras.
- **Coverage omits all of `lib/`** (`[tool.coverage.run] omit`) — the codec has direct tests
  (`tests/test_functions.py`), but **udpserver has none** (see Finding 2). A failure-path test
  suite for the send/recv loops is the natural first step.

### Proposed direction

Small additive CI steps first (`black --check`); mypy enforcement and `lib/` coverage are
separate conversations. None of these block proposals 001/002.