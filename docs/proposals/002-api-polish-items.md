# Proposal 002: Small API polish items

> **Status:** Proposed — three independently approvable fixes; zero behaviour change for working
> callers. Companion to [001](001-bytes-edt-normalization.md) but does not depend on it.
> **Created:** 2026-12-16 · **Source:** December 2026 codebase review (538 tests green,
> black/flake8 clean at review time)

---

## P1 — `getMessage()` honours its documented "None if not found" contract

**File:** `pychonet/EchonetInstance.py:90-109`

### Problem

```python
    async def getMessage(self, epc: int, pdc: int = 0) -> Optional[Any]:
        """...
        Returns:
            The property value or None if not found
        """
        opc = [{"EPC": epc, "PDC": pdc}]
        response = await self._api.echonetMessage(...)
        if not response:
            return None
        edt = self._api._state[self._host]["instances"][self._eojgc][self._eojcc][
            self._eojci
        ][epc]          # ← KeyError if the EPC was never stored
        return edt
```

The guard covers request failure (`False` = timeout, `None` = queue busy) but not the case where
the request **succeeded yet the EPC is absent from state**. Spec-legal triggers:

1. The device omits the EPC from its GETRES — the ECHONET Lite spec allows a device to respond
   with fewer properties than requested. The receive handler stores only present EPCs,
   `failure_count` stays 0, so `is_success=True`, then the state lookup raises `KeyError`.
2. GETMAP not yet populated: `echonetMessage` filters requested EPCs against GETMAP inside
   `except KeyError: pass` (`echonetapiclient.py:347-348`), so an unsupported EPC goes on the
   wire, the device ignores it → case 1.

The docstring already promises `None`, and the sibling `update()` already maps missing EPCs to
`None` (`EchonetInstance.py:225-231`). `getMessage` is the outlier.

### Proposed fix

```diff
         if not response:
             return None
-        edt = self._api._state[self._host]["instances"][self._eojgc][self._eojcc][
-            self._eojci
-        ][epc]
-        return edt
+        instance_state = (
+            self._api._state[self._host]["instances"][self._eojgc][self._eojcc][
+                self._eojci
+            ]
+        )
+        # A successful GET does not guarantee the device reported every
+        # requested EPC (the spec allows GETRES to omit unsupported
+        # properties). Honor the documented contract instead of KeyError.
+        return instance_state.get(epc)
```

### Test

Stub API whose `echonetMessage` returns `True` but whose state lacks the EPC → `getMessage`
returns `None` (no `KeyError`). Happy path unchanged. (Natural home: the new
`tests/test_echonet_instance.py` from [001](001-bytes-edt-normalization.md), or an equivalent
standalone test file if 001 is not implemented.)

### Risk

Only observable difference: the `KeyError` case becomes `None` — matching the documented
contract. A caller depending on `KeyError` (pathological) would notice; no known callers do.

---

## P2 — `import time` to module top

**File:** `pychonet/echonetapiclient.py:1-2, 79-83`

### Problem

`echonetMessageReceived()` — the per-datagram hot path — contains a mid-function import:

```python
    async def echonetMessageReceived(self, raw_data, addr) -> None:
        updated = False
        host = addr[0]
        import time as _time          # ← PEP 8 outlier; added inline during v2.8.0

        self._last_activity[host] = _time.monotonic()
```

Not a performance issue (module caching makes the re-import a dict lookup), but: a convention
violation, a "scar" that invites the next buried import, and a readability cost in the function
that already carries a `# noqa: C901` complexity exemption.

### Proposed fix

```diff
 import asyncio
+import time
 from typing import Callable, Dict, List, Tuple, Any, Optional
@@
         updated = False
         host = addr[0]
-        import time as _time
-
-        self._last_activity[host] = _time.monotonic()
+        self._last_activity[host] = time.monotonic()
```

No `time` name collision in the module (verified). Zero behaviour change; the full test suite
confirms.

---

## P3 — Example scripts use the public API

**Files:** `example_async.py:34-35,42,46`, `troubleshoot.py:19`

### Problem

The repo's own v2.7.0 added a public configuration/state API precisely to replace private
attribute access — `echonetapiclient.py:658-664` states the intent:

> "Provides clean alternatives to direct private attribute access, addressing the coupling
> concern raised about external code touching `_state`, `_message_timeout`, `_logger`,
> `_debug_flag`, ..."

But the bundled examples still poke privates — and examples are copy-paste teaching material for
downstream consumers (including Home Assistant integration authors):

| Location | Current | Replacement |
|---|---|---|
| `example_async.py:34-35` | `server._debug_flag = True` / `server._message_timeout = 300` | `server.configure(debug=True, message_timeout=300)` |
| `example_async.py:42` | `server._state[target]` | `server.state[target]` |
| `example_async.py:46` | `server._state[target]` | `server.state[target]` |
| `troubleshoot.py:19` | `server._debug_flag = True` | `server.configure(debug=True)` |

`configure()` performs the exact same attribute assignments; the `state` property returns the
same live dict. Zero behaviour change. Both scripts are manually-run tools nothing imports.

### Scope note

`EchonetInstance` itself still reads `self._api._state` internally (getMessage, update,
getSetProperties...). That library-internal coupling is known architectural debt — a dedicated
design discussion, deliberately **out of scope** here. Fixing the examples is the cheap 80% win:
it stops teaching the bad pattern.

---

## Validation & commit strategy

- Full pytest run (538 + the P1 test), `black --check`, `flake8` on touched files.
- `flake8`/`py_compile` on the two scripts (they need live devices to run meaningfully).
- One commit ("api polish") or three small commits — maintainer's preference.