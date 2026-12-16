"""Unit tests for HumanDetectionSensor ECHONET device class.

EOJ: group=0x00, class=0x07 (human detection sensor).
"""

import unittest
from pychonet.HumanDetectionSensor import HumanDetectionSensor


class MockECHONETAPIClient:
    """Mock API client for testing HumanDetectionSensor functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.62": {
                "instances": {
                    0x00: {  # EoJGC: sensor-related device group
                        0x07: {  # EoJCC: human detection sensor
                            0x01: {  # Instance code
                                0x80: b"\x30",  # Operation status: on
                                0xB1: b"\x41",  # Detection status: detected
                                0x9F: [0x80, 0xB1],  # GETMAP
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


class TestHumanDetectionSensor(unittest.IsolatedAsyncioTestCase):
    """Test cases for HumanDetectionSensor device class.

    Note: getMessage() returns raw bytes. Only update() with EPC_FUNCTIONS
    applies decoding to return formatted values.
    """

    async def test_getOperationStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = HumanDetectionSensor("192.168.1.62", api_connector)

        status = await sensor.getOperationStatus()
        self.assertEqual(status, b"\x30")  # on (raw bytes)

    async def test_setOperationStatus(self):
        api_connector = MockECHONETAPIClient()
        sensor = HumanDetectionSensor("192.168.1.62", api_connector)

        result = await sensor.setOperationStatus(0x31)  # off
        self.assertTrue(result)

    async def test_getHumanDetectionStatus_returns_bytes(self):
        """getMessage-based getter returns raw bytes, not the decoded string.

        The method docstring claims a decoded string, but it delegates to
        getMessage() which returns the raw EDT bytes.
        """
        api_connector = MockECHONETAPIClient()
        sensor = HumanDetectionSensor("192.168.1.62", api_connector)

        status = await sensor.getHumanDetectionStatus()
        self.assertEqual(status, b"\x41")  # detected (raw bytes)

    async def test_update_decodes_operation_status(self):
        api_connector = MockECHONETAPIClient()
        sensor = HumanDetectionSensor("192.168.1.62", api_connector)

        status = await sensor.update(0x80)
        self.assertEqual(status, "on")

    async def test_update_decodes_detection_status(self):
        api_connector = MockECHONETAPIClient()
        sensor = HumanDetectionSensor("192.168.1.62", api_connector)

        status = await sensor.update(0xB1)
        self.assertEqual(status, "detected")

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        sensor = HumanDetectionSensor("192.168.1.62", api_connector)

        data = await sensor.update()
        self.assertEqual(data, {0x80: "on", 0xB1: "detected"})


if __name__ == "__main__":
    unittest.main()
