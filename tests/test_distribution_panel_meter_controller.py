"""Unit tests for DistributionPanelMeterController ECHONET device class.

EOJ: group=0x05, class=0xFF (controller managing connected devices).

This class uses snake_case method names (unlike most other classes).
"""

import unittest
from pychonet.DistributionPanelMeterController import (
    DistributionPanelMeterController,
)


class MockECHONETAPIClient:
    """Mock API client for testing DistributionPanelMeterController."""

    def __init__(self):
        self._state = {
            "192.168.1.72": {
                "instances": {
                    0x05: {  # EoJGC: controller group
                        0xFF: {  # EoJCC: controller class
                            0x01: {  # Instance code
                                0x81: b"\x01\x02",  # Installation location (raw bytes)
                                0x87: b"\x64",  # Current limit: 100 %
                                0xC0: b"CTRL01",  # Controller ID (null-padded string)
                                0xC1: b"\x00\x03",  # Number of controlled devices: 3
                                0xC6: b"\x41",  # Connection status: connected
                                0x9F: [0x81, 0x87, 0xC0, 0xC1, 0xC6],  # GETMAP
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


class TestDistributionPanelMeterController(unittest.IsolatedAsyncioTestCase):
    """Test cases for DistributionPanelMeterController device class.

    Note: getMessage() returns raw bytes. Only update() with EPC_FUNCTIONS
    applies decoding to return formatted values.
    """

    async def test_get_controller_id_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        controller_id = await controller.get_controller_id()
        self.assertEqual(controller_id, b"CTRL01")

    async def test_set_controller_id(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        result = await controller.set_controller_id(b"CTRL02")
        self.assertTrue(result)

    async def test_get_connection_status_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        status = await controller.get_connection_status()
        self.assertEqual(status, b"\x41")

    async def test_set_power_limit(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        result = await controller.set_power_limit(5000)
        self.assertTrue(result)

    async def test_set_current_limit(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        result = await controller.set_current_limit(80)
        self.assertTrue(result)

    async def test_update_decodes_string_and_int(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        self.assertEqual(await controller.update(0xC0), "CTRL01")
        self.assertEqual(await controller.update(0xC1), 3)
        # 0x87 is in EPC_SUPER but has no super *function*, so update()
        # returns the raw hex string instead of calling the class-level
        # _int decoder. Documents existing library behaviour.
        self.assertEqual(await controller.update(0x87), "64")

    async def test_update_decodes_connection_status(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        status = await controller.update(0xC6)
        self.assertEqual(status, "connected")  # DICT_CONNECTION_STATUS[0x41]

    async def test_update_decodes_raw_bytes(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        location = await controller.update(0x81)
        self.assertEqual(location, "0102")  # _raw_bytes hex encoding

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        controller = DistributionPanelMeterController("192.168.1.72", api_connector)

        data = await controller.update()
        self.assertEqual(data[0xC0], "CTRL01")
        self.assertEqual(data[0xC6], "connected")
        self.assertEqual(data[0x81], "0102")


if __name__ == "__main__":
    unittest.main()
