"""Unit tests for DistributedGeneratorElectricEnergyMeter ECHONET device class.

EOJ: group=0x02, class=0x8E (distributed generator electric energy meter).

The class exposes no convenience methods beyond the base EchonetInstance
API, so coverage focuses on EPC_FUNCTIONS decoding via update().
"""

import unittest
from pychonet.DistributedGeneratorElectricEnergyMeter import (
    DistributedGeneratorElectricEnergyMeter,
    _028ED4,
)


class MockECHONETAPIClient:
    """Mock API client for testing DistributedGeneratorElectricEnergyMeter."""

    def __init__(self):
        self._state = {
            "192.168.1.68": {
                "instances": {
                    0x02: {  # EoJGC: housing/facility-related device group
                        0x8E: {  # EoJCC: distributed generator meter
                            0x01: {  # Instance code
                                0x98: b"\x07\xe9\x0c\x1e",  # Date: 2025:12:30
                                0xD4: b"\x01",  # Unit: 0.1 kWh
                                0xE0: b"\x00\x01\x86\xa0",  # Cumulative AC input: 100000
                                0xE2: b"\x00\x00\x4e\x20",  # Cumulative AC output: 20000
                                0xE9: b"\xff\xff\xff\x64",  # Instantaneous power: -156 (signed)
                                0x9F: [0x98, 0xD4, 0xE0, 0xE2, 0xE9],  # GETMAP
                            }
                        }
                    },
                },
            },
        }

    async def echonetMessage(
        self, host, eojgc, eojcc, eojci, message_type, opc
    ):  # pylint: disable=unused-argument
        """Simulate successful ECHONET message response."""
        return True


class TestDistributedGeneratorUnitDecoder(unittest.TestCase):
    """Direct tests for the _028ED4 unit multiplier decoder."""

    def test_known_units(self):
        self.assertEqual(_028ED4(b"\x00"), 1)
        self.assertEqual(_028ED4(b"\x01"), 0.1)
        self.assertEqual(_028ED4(b"\x03"), 0.001)

    def test_unknown_unit_returns_none(self):
        self.assertIsNone(_028ED4(b"\x07"))


class TestDistributedGeneratorElectricEnergyMeter(unittest.IsolatedAsyncioTestCase):
    """Test cases for DistributedGeneratorElectricEnergyMeter decoding."""

    async def test_update_decodes_unit(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributedGeneratorElectricEnergyMeter("192.168.1.68", api_connector)

        unit = await meter.update(0xD4)
        self.assertEqual(unit, 0.1)

    async def test_update_decodes_date_with_super_function(self):
        """0x98 is decoded by the superclass function as YYYY:MM:DD.

        The EDT is four bytes: a two-byte year, then month and day.
        """
        api_connector = MockECHONETAPIClient()
        meter = DistributedGeneratorElectricEnergyMeter("192.168.1.68", api_connector)

        date = await meter.update(0x98)
        self.assertEqual(date, "2025:12:30")

        meter._epc_data[0x98] = b"\x00\x00\x07\xe9\x00\x0c\x00\x1e"
        self.assertIsNone(await meter.update(0x98, no_request=True))

    async def test_update_decodes_cumulative_energy(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributedGeneratorElectricEnergyMeter("192.168.1.68", api_connector)

        self.assertEqual(await meter.update(0xE0), 100000)  # AC input
        self.assertEqual(await meter.update(0xE2), 20000)  # AC output

    async def test_update_decodes_signed_instantaneous_power(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributedGeneratorElectricEnergyMeter("192.168.1.68", api_connector)

        power = await meter.update(0xE9)
        self.assertEqual(power, -156)  # negative = export direction

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributedGeneratorElectricEnergyMeter("192.168.1.68", api_connector)

        data = await meter.update()
        self.assertEqual(data[0xD4], 0.1)
        self.assertEqual(data[0xE0], 100000)
        self.assertEqual(data[0xE9], -156)


if __name__ == "__main__":
    unittest.main()
