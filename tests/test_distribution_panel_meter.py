"""Unit tests for DistributionPanelMeter ECHONET device class.

EOJ: group=0x02, class=0x87 (distribution panel meter).

The class exposes no convenience methods beyond the base EchonetInstance
API, so coverage focuses on the module-level decoder functions and on
EPC_FUNCTIONS decoding via update().
"""

import unittest
from pychonet.DistributionPanelMeter import (
    DistributionPanelMeter,
    _028788,
    _028789,
    _0287B3,
    _0287C2,
    _0287C7,
    _0287C8,
)


class MockECHONETAPIClient:
    """Mock API client for testing DistributionPanelMeter functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.71": {
                "instances": {
                    0x02: {  # EoJGC: housing/facility-related device group
                        0x87: {  # EoJCC: distribution panel meter
                            0x01: {  # Instance code
                                0xC0: b"\x00\x01\x86\xa0",  # Cumulative energy (normal): 100000
                                0xC2: b"\x01",  # Unit: 0.1 kWh
                                0xC6: b"\xff\xff",  # Instantaneous energy: -1 (signed)
                                0x9F: [0xC0, 0xC2, 0xC6],  # GETMAP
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


class TestDistributionPanelMeterDecoders(unittest.TestCase):
    """Direct tests for the module-level EPC decoder functions."""

    def test_unit_multiplier(self):
        self.assertEqual(_0287C2(b"\x00"), 1)
        self.assertEqual(_0287C2(b"\x01"), 0.1)
        self.assertEqual(_0287C2(b"\x0c"), 1000)
        self.assertIsNone(_0287C2(b"\x07"))  # unknown unit

    def test_cumulative_energy_list_simplex(self):
        # [start, range, then range x uint32]
        edt = b"\x01\x02\x00\x00\x00\x0a\x00\x00\x00\x14"
        self.assertEqual(_0287B3(edt), {"start": 1, "range": 2, "values": [10, 20]})

    def test_instantaneous_currents(self):
        # R and T phases, each int16 divided by 10
        self.assertEqual(
            _0287C7(b"\x00\xc8\x00\x64"),
            {"r_phase_amperes": 20.0, "t_phase_amperes": 10.0},
        )

    def test_instantaneous_currents_not_measured(self):
        # 0x7FFE (3276.6) means "not measured" -> None
        result = _0287C7(b"\x00\xc8\x7f\xfe")
        self.assertEqual(result["r_phase_amperes"], 20.0)
        self.assertIsNone(result["t_phase_amperes"])

    def test_instantaneous_voltages(self):
        self.assertEqual(
            _0287C8(b"\x00\xc8\x00\x64"),
            {"r_sn_voltage": 20.0, "sn_t_voltage": 10.0},
        )

    def test_fault_status(self):
        self.assertTrue(_028788(b"\x41"))  # fault occurred
        self.assertFalse(_028788(b"\x42"))  # no fault
        self.assertIsNone(_028788(b"\x99"))  # unexpected value

    def test_fault_description(self):
        self.assertEqual(
            _028789(b"\x00\x00"),
            {"code": 0, "description": "No fault"},
        )
        result = _028789(b"\x00\x01")
        self.assertEqual(result["code"], 1)
        self.assertIn("turn off power", result["description"])


class TestDistributionPanelMeterUpdate(unittest.IsolatedAsyncioTestCase):
    """EPC_FUNCTIONS decoding through update()."""

    async def test_update_decodes_cumulative_energy(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributionPanelMeter("192.168.1.71", api_connector)

        energy = await meter.update(0xC0)
        self.assertEqual(energy, 100000)

    async def test_update_decodes_unit(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributionPanelMeter("192.168.1.71", api_connector)

        unit = await meter.update(0xC2)
        self.assertEqual(unit, 0.1)

    async def test_update_decodes_signed_instantaneous_energy(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributionPanelMeter("192.168.1.71", api_connector)

        energy = await meter.update(0xC6)
        self.assertEqual(energy, -1)

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        meter = DistributionPanelMeter("192.168.1.71", api_connector)

        data = await meter.update()
        self.assertEqual(data[0xC0], 100000)
        self.assertEqual(data[0xC2], 0.1)
        self.assertEqual(data[0xC6], -1)


if __name__ == "__main__":
    unittest.main()
