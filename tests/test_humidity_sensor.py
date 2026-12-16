"""Unit tests for HumiditySensor ECHONET device class.

EOJ: group=0x00, class=0x12 (dedicated humidity sensor).
"""

import unittest
from pychonet.HumiditySensor import HumiditySensor, _0012E0


class MockECHONETAPIClient:
    """Mock API client for testing HumiditySensor functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.63": {
                "instances": {
                    0x00: {  # EoJGC: sensor-related device group
                        0x12: {  # EoJCC: humidity sensor
                            0x01: {  # Instance code
                                0xE0: b"\x37",  # Measured humidity: 55 %
                                0x9F: [0xE0],  # GETMAP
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


class TestHumiditySensorDecoder(unittest.TestCase):
    """Direct tests for the _0012E0 humidity decoder."""

    def test_decoder_converts_to_float_percent(self):
        self.assertEqual(_0012E0(b"\x00"), 0.0)
        self.assertEqual(_0012E0(b"\x37"), 55.0)
        self.assertEqual(_0012E0(b"\x64"), 100.0)


class TestHumiditySensor(unittest.IsolatedAsyncioTestCase):
    """Test cases for HumiditySensor device class."""

    async def test_getMeasuredHumidity_returns_bytes(self):
        """getMeasuredHumidity() returns the raw EDT bytes.

        Note: the method is defined as non-async but returns the getMessage()
        coroutine, so callers must await it.
        """
        api_connector = MockECHONETAPIClient()
        sensor = HumiditySensor("192.168.1.63", api_connector)

        humidity = await sensor.getMeasuredHumidity()
        self.assertEqual(humidity, b"\x37")

    async def test_update_decodes_humidity(self):
        api_connector = MockECHONETAPIClient()
        sensor = HumiditySensor("192.168.1.63", api_connector)

        humidity = await sensor.update(0xE0)
        self.assertEqual(humidity, 55.0)

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        sensor = HumiditySensor("192.168.1.63", api_connector)

        # GETMAP holds a single EPC, so update() returns the decoded value
        # directly rather than a dict (see EchonetInstance.update()).
        self.assertEqual(await sensor.update(), 55.0)


if __name__ == "__main__":
    unittest.main()
