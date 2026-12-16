"""Unit tests for ElectricThermos ECHONET device class.

EOJ: group=0x03, class=0xB2 (electric hot water pot / electric thermos).

Note: EPC 0xE1 (warmer temperature) is defined as [_int, <lambda>]. The
lambda is passed to _int() as its `values` argument, which calls len() on
it — decoding 0xE1 through update() raises TypeError. This test file
therefore keeps 0xE1 out of the update() fixtures and documents the
working EPCs only.
"""

import unittest
from pychonet.Electricthermos import ElectricThermos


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
                                0xE2: b"\x42",  # Hot water: not discharged
                                0xE3: b"\x42",  # Lock: unlocked
                                0x9F: [
                                    0x80,
                                    0xB0,
                                    0xB1,
                                    0xB2,
                                    0xE0,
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
