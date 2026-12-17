# Pychonet

[![GitHub Release][releases-shield]][releases]
[![License][license-shield]](LICENSE)
![Project Maintenance][maintenance-shield]

A Python library for interfacing with the ECHONET Lite protocol as commonly used in Japan.
Useful for interfacing with HVACs, lighting systems, electric car chargers, solar systems,
distribution panel meters, water heaters, and many other devices that support ECHONET Lite.

Designed to work with Python 3.11+ (tested on 3.11-3.14). Built on asyncio for compatibility with Home Assistant
and other async frameworks.

> ⚠️ **Project status: maintenance mode.** This project is no longer under active feature development. Sayurin's [pyhems](https://github.com/sayurin/pyhems) is a modern, actively developed alternative.
> PRs from the community will still be welcomed. 
>
> I want to thank everyone for their support the last 8 years; especially all the contributors. It wasn't exactly on my bingo card in 2018 here in Australia of all places, to publish a library to pypi for integrating with Japanese smart appliances, yet here we are. It's been a fun project; it is now time for me to enjoy life with my kids without having to worry about supporting someone else's EV smart charger/discharger, rice cookers, or smart power conditioners!

## Installation

```bash
pip install pychonet
```

## Basic Usage

### Start the ECHONET Lite listener

```python
import asyncio
from pychonet.lib.udpserver import UDPServer
from pychonet import ECHONETAPIClient as api

async def main():
    udp = UDPServer()
    udp.run("0.0.0.0", 3610, loop=asyncio.get_running_loop())
    server = api(server=udp)
    # ...the snippets below run inside this coroutine...

asyncio.run(main())
```

### Configure the client

```python
import logging
_LOGGER = logging.getLogger(__name__)

server.configure(
    message_timeout=50,       # 50 ticks × 0.1s = 5s per request (default: 200 = 20s)
    logger=_LOGGER.debug,     # route pychonet logs to your logger
    debug=True,               # enable verbose internal logging
    discover_callback=my_cb,  # async callback when unknown host is detected
)
```

### Discover devices

```python
# Discover instances on a host
await server.discover('192.168.1.6')

# Register multicast for the interface used to reach a host
server.register_multicast('192.168.1.6')
```

### Pre-populate instance state (without network discovery)

Useful when restoring known device state from stored configuration:

```python
server.register_instance(
    host='192.168.1.6',
    eojgc=1, eojcc=48, eojci=1,
    ntfmap=[0x80, 0x81, 0x88],   # STATMAP — EPCs the device pushes notifications for
    setmap=[0x80, 0x81, 0xB3],   # SETMAP
    getmap=[0x80, 0x81, 0x88, 0xB3, 0xBB],  # GETMAP
    uid='abc123',
)
```

### Unregister a host (e.g. on shutdown)

```python
server.unregister_host('192.168.1.6')
```

### Create a device instance

```python
from pychonet import Factory

# Using the Factory (recommended — selects the correct class automatically)
device = Factory('192.168.1.6', server, 1, 48, 1)

# Or directly
from pychonet import HomeAirConditioner
aircon = HomeAirConditioner('192.168.1.6', server)
```

### Read EPC values

```python
# Read all supported EPCs
data = await device.update()

# Read specific EPCs
data = await device.update([0x80, 0xBB, 0xB3])

# Read from local cache (no network request)
data = await device.update([0x80], no_request=True)
```

### Write EPC values

```python
# Set a single EPC (EDT is an int, not bytes)
await device.setMessage(0x80, 0x30)  # operating status = on

# Set multiple EPCs
await device.setMessages([
    {'EPC': 0x80, 'EDT': 0x30},
    {'EPC': 0xB3, 'EDT': 0x41},
])
```

### Register custom EPC decode functions (quirks)

For devices with non-standard EPC behaviour, register instance-level overrides:

```python
def my_custom_decoder(edt):
    return {'value': int.from_bytes(edt, 'big')}

device.register_epc_function(0xB3, my_custom_decoder)
```

This creates an instance-level override — the custom function only applies to this
device instance, not all instances of the same device class.

### Push notifications

Register a callback to receive unsolicited INF packets from the device:

```python
async def on_update(isPush: bool):
    data = await device.update([0x80, 0x88], no_request=True)
    print(f"Device state changed: {data}")

server.register_async_update_callbacks('192.168.1.6', 1, 48, 1, on_update)
```

Unregister when done:

```python
server.unregister_async_update_callbacks('192.168.1.6', 1, 48, 1)
```

### Populate property maps

```python
await server.getAllPropertyMaps('192.168.1.6', 1, 48, 1)
```

## Return values from `update()`

| Return value | Meaning |
|---|---|
| `dict` | Success — EPC values keyed by EPC code |
| `None` | pychonet `_waiting` queue was busy — request not sent, serve cached data |
| Raises `TimeoutError` | Request sent but device did not respond |

`None` (queue busy) should be treated as a cache-serve rather than an error. A `TimeoutError`
indicates the device genuinely did not respond within `message_timeout` ticks.

## Device Classes

pychonet includes classes for many ECHONET Lite device types. Each class provides
an `EPC_FUNCTIONS` dict mapping EPC codes to decode functions, and inherits the
generic `update()` and `setMessage()` API from `EchonetInstance`.

Use `Factory()` to automatically select the correct class based on `eojgc`/`eojcc`:

```python
from pychonet import Factory
device = Factory(host, server, eojgc, eojcc, eojci)
```

For device types not yet supported, `EchonetInstance` provides raw connectivity
and the generic `update()`/`setMessage()` API works for any EPC.

The distributed generator electric energy meter (`0x028E`) decodes Release R rev.4
AC and DC energy totals, half-hour histories, fixed-time readings, and tolerance
classes. Multiply energy counts by the factor from EPC `0xD4` to get kWh.
`FrequencyRegulation` (`0x02A7`) decodes the clock, priority and history
settings, and per-second power history. Its properties without a dedicated
decoder are available as hexadecimal values via `update()`.

## Using with Home Assistant

For Home Assistant users there is a dedicated integration installable via HACS:

**https://github.com/scottyphillips/echonetlite_homeassistant**

## Hall of Fame

Big thanks to Naoki Sawada (nao-pon) for many excellent updates including push
notification support via multicast.
どうもありがとうございます！

Thanks to Jason Nader for quality of life updates to the codebase and documentation.

Thanks to khcnz (Karl Chaffey) and gvs for helping refactor the old code
and contributing to testing.

Thanks to Dick Swart, Masaki Tagawa, Paul, khcnz, Kolodnerd, Leonunix, and Alfie Gerner
for contributing code updates to this library.

Thanks to Jeffro Carr who inspired me to write a native Python ECHONET library
for Home Assistant.

Thanks to Futomi Hatano for open sourcing a well-documented ECHONET Lite library
in Node JS: https://github.com/futomi/node-echonet-lite

Extra Special thanks to 'sayurin' for offering up so many constructive ideas on how to make this project better,

## References

- [ECHONET Lite Specification, Version 1.14](https://echonet.jp/spec_v114_lite_en/)
- [Device Object Appendix, Release R rev.4](https://echonet.jp/spec_object_rr4_en/)
- [Machine Readable Appendix 1.4.0, Release R rev.3](https://echonet.jp/spec_mra_rr3/)
- A machine-readable copy of the MRA 1.4.0 archive is vendored under
  `pychonet/mraData/` as reference material for contributors and development
  tools. It is not imported at runtime and not included in the package. The
  archive's `metaData.json` reports `dataVersion` as `1.3.2`; this field keeps
  the value supplied by the Consortium. `bin/generate_epc_mra.py` copies the
  property names that `EPC_CODE` lacks into `pychonet/lib/epc_mra.py`.

## License

MIT License — refer to LICENSE for details.

Portions of 'ECHONET Lite Device Emulator' (Copyright 2020 Kanagawa Institute of Technology)
have been used. Licensed under MIT.

The UDP code is based on 'aio-udp-server' (Copyright 2021 Dmitriy Bashkirtsev).
Licensed under GPL: https://github.com/bashkirtsevich-llc/aioudp

---
[pychonet]: https://github.com/scottyphillips/pychonet
[releases-shield]: https://img.shields.io/github/release/scottyphillips/pychonet.svg?style=for-the-badge
[releases]: https://github.com/scottyphillips/pychonet/releases
[license-shield]: https://img.shields.io/github/license/scottyphillips/pychonet?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/Maintainer-Scott%20Phillips-blue?style=for-the-badge
