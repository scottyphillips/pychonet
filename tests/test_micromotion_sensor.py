"""Unit tests for MicromotionSensor ECHONET device class.

EOJ: group=0x00, class=0x26 (micromotion sensor).

Note: EPCs 0xB2, 0xBC and 0xBD use 1-element EPC_FUNCTIONS entries
([_int]), which is the entry shape affected by the call_epc_function
dispatch bug fixed after v2.6.0 — update() coverage here guards that.
"""

import unittest
from pychonet.MicromotionSensor import MicromotionSensor


class MockECHONETAPIClient:
    """Mock API client for testing MicromotionSensor functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.60": {
                "instances": {
                    0x00: {  # EoJGC: sensor-related device group
                        0x26: {  # EoJCC: micromotion sensor
                            0x01: {  # Instance code
                                0x80: b"\x30",  # Operation status: on
                                0xB0: b"\x33",  # Detection threshold: level-3
                                0xB1: b"\x41",  # Detection status: detected
                                0xB2: b"\x00\x05",  # Detection counter: 5
                                0xBC: b"\x00\x0a",  # Sampling count: 10
                                0xBD: b"\x01\x2c",  # Sampling cycle: 300 msec
                                0x9F: [0x80, 0xB0, 0xB1, 0xB2, 0xBC, 0xBD],  # GETMAP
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


class TestMicromotionSensor(unittest.IsolatedAsyncioTestCase):
    """Test cases for MicromotionSensor device class.

    Note: getMessage() returns raw bytes. Only update() with EPC_FUNCTIONS
    applies decoding to return formatted values.
    """

    async def test_getOperationStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = MicromotionSensor("192.168.1.60", api_connector)

        status = await sensor.getOperationStatus()
        self.assertEqual(status, b"\x30")  # on (raw bytes)

    async def test_setOperationStatus(self):
        api_connector = MockECHONETAPIClient()
        sensor = MicromotionSensor("192.168.1.60", api_connector)

        result = await sensor.setOperationStatus(0x31)  # off
        self.assertTrue(result)

    async def test_getDetectionCounter_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = MicromotionSensor("192.168.1.60", api_connector)

        count = await sensor.getDetectionCounter()
        self.assertEqual(count, b"\x00\x05")  # raw bytes

    async def test_getSamplingCount_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = MicromotionSensor("192.168.1.60", api_connector)

        count = await sensor.getSamplingCount()
        self.assertEqual(count, b"\x00\x0a")

    async def test_update_decodes_threshold_level(self):
        api_connector = MockECHONETAPIClient()
        sensor = MicromotionSensor("192.168.1.60", api_connector)

        level = await sensor.update(0xB0)
        self.assertEqual(level, "level-3")  # DICT_31_8_LEVELS[0x33]

    async def test_update_decodes_detection_status(self):
        api_connector = MockECHONETAPIClient()
        sensor = MicromotionSensor("192.168.1.60", api_connector)

        status = await sensor.update(0xB1)
        self.assertEqual(status, "detected")

    async def test_update_decodes_single_element_entries(self):
        """Regression: 1-element [_int] entries must decode via update()."""
        api_connector = MockECHONETAPIClient()
        sensor = MicromotionSensor("192.168.1.60", api_connector)

        data = await sensor.update()

        self.assertEqual(data[0x80], "on")
        self.assertEqual(data[0xB2], 5)  # detection counter
        self.assertEqual(data[0xBC], 10)  # sampling count
        self.assertEqual(data[0xBD], 300)  # sampling cycle (msec)


if __name__ == "__main__":
    unittest.main()
