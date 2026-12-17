"""Unit tests for PassageSensor ECHONET device class.

EOJ: group=0x00, class=0x27 (passage sensor).
"""

import unittest
from pychonet.PassageSensor import PassageSensor


class MockECHONETAPIClient:
    """Mock API client for testing PassageSensor functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.61": {
                "instances": {
                    0x00: {  # EoJGC: sensor-related device group
                        0x27: {  # EoJCC: passage sensor
                            0x01: {  # Instance code
                                0x80: b"\x30",  # Operation status: on
                                0xB0: b"\x35",  # Detection threshold: level-5
                                0xBE: b"\x01\xf4",  # Hold time: 500 ms
                                0xE0: b"\x32",  # Direction: direction-2
                                0x9F: [0x80, 0xB0, 0xBE, 0xE0],  # GETMAP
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


class TestPassageSensor(unittest.IsolatedAsyncioTestCase):
    """Test cases for PassageSensor device class.

    Note: getMessage() returns raw bytes. Only update() with EPC_FUNCTIONS
    applies decoding to return formatted values.
    """

    async def test_getOperationStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        status = await sensor.getOperationStatus()
        self.assertEqual(status, b"\x30")  # on (raw bytes)

    async def test_setOperationStatus(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        result = await sensor.setOperationStatus(0x31)  # off
        self.assertTrue(result)

    async def test_getDetectionThresholdLevel_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        level = await sensor.getDetectionThresholdLevel()
        self.assertEqual(level, b"\x35")

    async def test_setDetectionThresholdLevel(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        result = await sensor.setDetectionThresholdLevel(0x38)  # level-8
        self.assertTrue(result)

    async def test_getPassageDetectionHoldTime_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        hold_time = await sensor.getPassageDetectionHoldTime()
        self.assertEqual(hold_time, b"\x01\xf4")

    async def test_setPassageDetectionHoldTime(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        result = await sensor.setPassageDetectionHoldTime(250)
        self.assertTrue(result)

    async def test_update_decodes_threshold_level(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        level = await sensor.update(0xB0)
        self.assertEqual(level, "level-5")

    async def test_update_decodes_hold_time(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        hold_time = await sensor.update(0xBE)
        self.assertEqual(hold_time, 500)

    async def test_update_decodes_direction(self):
        api_connector = MockECHONETAPIClient()
        sensor = PassageSensor("192.168.1.61", api_connector)

        direction = await sensor.update(0xE0)
        self.assertEqual(direction, "direction-2")


if __name__ == "__main__":
    unittest.main()
