"""Unit tests for ElectricThermos ECHONET device class.

EOJ: group=0x03, class=0xB2 (electric hot water pot / electric thermos).
"""

import unittest
from pychonet.Electricthermos import ElectricThermos, _03B2E1


class MockECHONETAPIClient:
    """Mock API client for testing ElectricThermos functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.65": {
                "instances": {
                    0x03: {  # EoJGC: cooking/housework-related device group
                        0xB2: {  # EoJCC: electric thermos
                            0x01: {  # Instance code
                                0x80: b"\x30",  # Operation status: ON
                                0xB0: b"\x42",  # Cover: closed
                                0xB1: b"\x40",  # No-water warning: not found
                                0xB2: b"\x41",  # Boil-up setting: start
                                0xE0: b"\x42",  # Boil-up mode: normal warmer
                                0xE1: b"\x50",  # Warmer temperature: 80 C
                                0xE2: b"\x42",  # Hot water: not discharged
                                0xE3: b"\x42",  # Lock: unlocked
                                0x9F: [
                                    0x80,
                                    0xB0,
                                    0xB1,
                                    0xB2,
                                    0xE0,
                                    0xE1,
                                    0xE2,
                                    0xE3,
                                ],  # GETMAP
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


class TestElectricThermosWarmerTemperature(unittest.TestCase):
    """Direct tests for the _03B2E1 warmer-temperature decoder.

    Regression: 0xE1 was previously defined as [_int, <lambda>], which
    passed the lambda as _int()'s values dict and raised TypeError on
    any update() that included the EPC.
    """

    def test_valid_range(self):
        self.assertEqual(_03B2E1(b"\x00"), 0)
        self.assertEqual(_03B2E1(b"\x50"), 80)
        self.assertEqual(_03B2E1(b"\x64"), 100)

    def test_out_of_range_returns_none(self):
        self.assertIsNone(_03B2E1(b"\x65"))  # 101 C > 100 C max


class TestElectricThermos(unittest.IsolatedAsyncioTestCase):
    """Test cases for ElectricThermos device class.

    Note: getMessage() returns raw bytes. Only update() with EPC_FUNCTIONS
    applies decoding to return formatted values.
    """

    async def test_getOperationStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        status = await thermos.getOperationStatus()
        self.assertEqual(status, b"\x30")

    async def test_setOperationStatus(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        result = await thermos.setOperationStatus(0x31)  # OFF
        self.assertTrue(result)

    async def test_getCoverStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        cover = await thermos.getCoverStatus()
        self.assertEqual(cover, b"\x42")

    async def test_getLockStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        lock = await thermos.getLockStatus()
        self.assertEqual(lock, b"\x42")

    async def test_setBoilUpSetting(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        result = await thermos.setBoilUpSetting(0x42)  # stop/warmer
        self.assertTrue(result)

    async def test_update_decodes_statuses(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        self.assertEqual(await thermos.update(0xB0), "Cover closed")
        self.assertEqual(await thermos.update(0xB1), "No-water condition not found")
        self.assertEqual(await thermos.update(0xB2), "Boil-up start")
        self.assertEqual(await thermos.update(0xE0), "Normal warmer")
        self.assertEqual(await thermos.update(0xE2), "Hot water not discharged")
        self.assertEqual(await thermos.update(0xE3), "Unlocked")

    async def test_update_decodes_warmer_temperature(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        temperature = await thermos.update(0xE1)
        self.assertEqual(temperature, 80)

    async def test_getWarmerTemperature_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        temperature = await thermos.getWarmerTemperature()
        self.assertEqual(temperature, b"\x50")

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        thermos = ElectricThermos("192.168.1.65", api_connector)

        data = await thermos.update()
        # 0x80 is decoded by EPC_SUPER_FUNCTIONS (DICT_30_ON_OFF, lowercase),
        # shadowing the class-level {0x30: 'ON'} entry.
        self.assertEqual(data[0x80], "on")
        self.assertEqual(data[0xB0], "Cover closed")
        self.assertEqual(data[0xE3], "Unlocked")


if __name__ == "__main__":
    unittest.main()
