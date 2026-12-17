"""Unit tests for BathroomDryer ECHONET device class.

EOJ: group=0x02, class=0x73 (bathroom dryer).

The class exposes no convenience methods beyond the base EchonetInstance
API, so coverage focuses on EPC_FUNCTIONS decoding via update().
"""

import unittest
from pychonet.BathroomDryer import BathroomDryer


class MockECHONETAPIClient:
    """Mock API client for testing BathroomDryer functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.66": {
                "instances": {
                    0x02: {  # EoJGC: housing/facility-related device group
                        0x73: {  # EoJCC: bathroom dryer
                            0x01: {  # Instance code
                                0xB0: b"\x40",  # Operation setting: drying
                                0xB4: b"\x34",  # Dryer operation setting: medium
                                0xBA: b"\x3c",  # Relative humidity: 60 %
                                0xBB: b"\x00\x19",  # Temperature: 25 C (signed)
                                0x91: b"\x07\x1e",  # ON timer time: 7:30
                                0xE0: b"\x41",  # Human body detection: on
                                0x9F: [0xB0, 0xB4, 0xBA, 0xBB, 0x91, 0xE0],  # GETMAP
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


class TestBathroomDryer(unittest.IsolatedAsyncioTestCase):
    """Test cases for BathroomDryer EPC decoding via update()."""

    async def test_update_decodes_operation_setting(self):
        api_connector = MockECHONETAPIClient()
        dryer = BathroomDryer("192.168.1.66", api_connector)

        setting = await dryer.update(0xB0)
        self.assertEqual(setting, "drying")

    async def test_update_decodes_merged_level_dicts(self):
        """0xB4 uses {**DICT_41_AUTO_STANDARD, **DICT_41_AUTO_8_LEVELS}.

        DICT_41_AUTO_8_LEVELS wins for 0x31-0x38, so 0x34 -> 'level-4'.
        """
        api_connector = MockECHONETAPIClient()
        dryer = BathroomDryer("192.168.1.66", api_connector)

        setting = await dryer.update(0xB4)
        self.assertEqual(setting, "level-4")

    async def test_update_decodes_measurements(self):
        api_connector = MockECHONETAPIClient()
        dryer = BathroomDryer("192.168.1.66", api_connector)

        self.assertEqual(await dryer.update(0xBA), 60)  # humidity %
        self.assertEqual(await dryer.update(0xBB), 25)  # temperature C

    async def test_update_decodes_timer(self):
        api_connector = MockECHONETAPIClient()
        dryer = BathroomDryer("192.168.1.66", api_connector)

        timer = await dryer.update(0x91)
        self.assertEqual(timer, "7:30")  # _hh_mm format

    async def test_update_decodes_human_detection(self):
        api_connector = MockECHONETAPIClient()
        dryer = BathroomDryer("192.168.1.66", api_connector)

        status = await dryer.update(0xE0)
        self.assertEqual(status, "on")  # DICT_41_ON_OFF[0x41]

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        dryer = BathroomDryer("192.168.1.66", api_connector)

        data = await dryer.update()
        self.assertEqual(data[0xB0], "drying")
        self.assertEqual(data[0xBB], 25)
        self.assertEqual(data[0x91], "7:30")


if __name__ == "__main__":
    unittest.main()
