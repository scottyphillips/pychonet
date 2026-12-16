"""Unit tests for call_epc_function EPC decoder dispatch.

Regression coverage for the `list(epc_function) == 3` bug introduced in
v2.6.0 (commit 9d6b794, Feb 2024): the condition compared a list to an
int and was always False, making the 3-arg branch dead code. As a result:

- 1-element list entries (e.g. ElectricVehicleCharger 0xC5 [_unsigned_long])
  raised IndexError when update() accessed the missing epc_function[1].
- 3-element list entries (e.g. WaterFlowMeter 0xE1 [_int, {...}, None])
  silently dropped their fallback argument, so unknown codes returned the
  _int() default "Invalid setting" instead of the intended None.
"""

import unittest

from pychonet.EchonetInstance import call_epc_function
from pychonet.ElectricVehicleCharger import ElectricVehicleCharger
from pychonet.WaterFlowMeter import WaterFlowMeter
from pychonet.lib.epc_functions import _int, _unsigned_long


class TestCallEpcFunction(unittest.TestCase):
    """Dispatch behaviour of call_epc_function for every entry shape."""

    def test_plain_function_entry(self):
        """A bare decoder function is called with just the EDT."""
        self.assertEqual(call_epc_function(_int, b"\x01"), 1)

    def test_two_element_list_entry(self):
        """[func, values] passes the value map as the second argument."""
        entry = [_int, {0x30: "on", 0x31: "off"}]
        self.assertEqual(call_epc_function(entry, b"\x30"), "on")
        self.assertEqual(call_epc_function(entry, b"\x31"), "off")

    def test_one_element_list_entry(self):
        """Regression: 1-element lists used to raise IndexError."""
        entry = [_unsigned_long]
        self.assertEqual(call_epc_function(entry, b"\x00\x00\x00\x64"), 100)

    def test_three_element_list_entry(self):
        """Regression: the 3rd element used to be silently dropped."""
        entry = [_int, {0x01: 0.1}, "unknown unit"]
        self.assertEqual(call_epc_function(entry, b"\x01"), 0.1)
        self.assertEqual(call_epc_function(entry, b"\x07"), "unknown unit")


class TestRealDeviceEntries(unittest.TestCase):
    """The dispatch fix verified against actual device EPC_FUNCTIONS."""

    def test_electric_vehicle_charger_single_element_entries(self):
        """EV charger 1-element entries must decode without IndexError."""
        for epc in (0xC5, 0xC8, 0xCA, 0xCE, 0xCF, 0xD0, 0xE6, 0xE7):
            entry = ElectricVehicleCharger.EPC_FUNCTIONS[epc]
            self.assertEqual(len(entry), 1, f"EPC 0x{epc:02X} shape changed")
            # Must not raise; _unsigned_long/_int return the raw integer
            # when no value map is supplied.
            call_epc_function(entry, b"\x00\x00\x00\x64")

    def test_water_flow_meter_unit_entry(self):
        """WaterFlowMeter 0xE1 keeps its intended None fallback."""
        entry = WaterFlowMeter.EPC_FUNCTIONS[0xE1]
        self.assertEqual(len(entry), 3, "EPC 0xE1 shape changed")
        self.assertEqual(call_epc_function(entry, b"\x01"), 0.1)
        # Unknown unit code returns the entry's fallback (None), not the
        # _int() default "Invalid setting".
        self.assertIsNone(call_epc_function(entry, b"\x07"))


class MockECHONETAPIClient:
    """Mock API client for testing update() decoding on an EV charger.

    GETMAP deliberately includes 0xC5, a 1-element EPC_FUNCTIONS entry,
    so update() exercises the decoder dispatch end to end.
    """

    def __init__(self):
        self._state = {
            "192.168.1.50": {
                "instances": {
                    0x02: {  # EoJGC: housing/facility-related device group
                        0xA1: {  # EoJCC: electric vehicle charger
                            0x01: {  # Instance code
                                0x80: b"\x30",  # Operation status: on
                                0xC5: b"\x00\x00\x00\x64",  # Rated charge capacity (100)
                                0x9F: [0x80, 0xC5],  # GETMAP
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


class TestChargerUpdateEndToEnd(unittest.IsolatedAsyncioTestCase):
    """update() must decode 1-element EPC entries instead of crashing."""

    async def test_update_decodes_single_element_epc(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleCharger("192.168.1.50", api_connector)

        data = await charger.update()

        self.assertEqual(data[0x80], "on")
        self.assertEqual(data[0xC5], 100)


if __name__ == "__main__":
    unittest.main()
