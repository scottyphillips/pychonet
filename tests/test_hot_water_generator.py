"""Unit tests for HotWaterGenerator ECHONET device class.

EOJ: group=0x02, class=0x72 (hot water generator / bath boiler).

The class exposes no convenience methods beyond the base EchonetInstance
API, so coverage focuses on EPC_FUNCTIONS decoding via update().
"""

import unittest
from pychonet.HotWaterGenerator import HotWaterGenerator


class MockECHONETAPIClient:
    """Mock API client for testing HotWaterGenerator functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.67": {
                "instances": {
                    0x02: {  # EoJGC: housing/facility-related device group
                        0x72: {  # EoJCC: hot water generator
                            0x01: {  # Instance code
                                0xD0: b"\x41",  # Heating status: heating
                                0xD1: b"\x2c",  # Hot water temperature: 44 C
                                0xDA: b"\x01\x1e",  # Auto operation duration: 1:30
                                0xD7: b"\x30",  # Mute setting: on
                                0xE8: b"\x33",  # Bath hot water volume 2: Level 3
                                0xED: b"\x06\x1e",  # Warmer ON timer time: 6:30
                                0x9F: [0xD0, 0xD1, 0xDA, 0xD7, 0xE8, 0xED],  # GETMAP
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


class TestHotWaterGenerator(unittest.IsolatedAsyncioTestCase):
    """Test cases for HotWaterGenerator EPC decoding via update()."""

    async def test_update_decodes_heating_status(self):
        api_connector = MockECHONETAPIClient()
        generator = HotWaterGenerator("192.168.1.67", api_connector)

        status = await generator.update(0xD0)
        self.assertEqual(status, "heating")

    async def test_update_decodes_temperature(self):
        api_connector = MockECHONETAPIClient()
        generator = HotWaterGenerator("192.168.1.67", api_connector)

        temperature = await generator.update(0xD1)
        self.assertEqual(temperature, 44)

    async def test_update_decodes_duration(self):
        """0xDA uses the custom _0272DA hh:mm decoder."""
        api_connector = MockECHONETAPIClient()
        generator = HotWaterGenerator("192.168.1.67", api_connector)

        duration = await generator.update(0xDA)
        self.assertEqual(duration, "1:30")

    async def test_update_decodes_mute_setting(self):
        api_connector = MockECHONETAPIClient()
        generator = HotWaterGenerator("192.168.1.67", api_connector)

        mute = await generator.update(0xD7)
        self.assertEqual(mute, "on")

    async def test_update_decodes_volume_level(self):
        api_connector = MockECHONETAPIClient()
        generator = HotWaterGenerator("192.168.1.67", api_connector)

        level = await generator.update(0xE8)
        self.assertEqual(level, "Level 3")

    async def test_update_decodes_timer(self):
        api_connector = MockECHONETAPIClient()
        generator = HotWaterGenerator("192.168.1.67", api_connector)

        # _hh_mm reads minutes as a plain integer (not BCD): 0x1E == 30
        timer = await generator.update(0xED)
        self.assertEqual(timer, "6:30")  # _hh_mm format

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        generator = HotWaterGenerator("192.168.1.67", api_connector)

        data = await generator.update()
        self.assertEqual(data[0xD0], "heating")
        self.assertEqual(data[0xDA], "1:30")
        self.assertEqual(data[0xE8], "Level 3")


if __name__ == "__main__":
    unittest.main()
