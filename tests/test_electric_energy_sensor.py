"""Unit tests for ElectricEnergySensor ECHONET device class.

EOJ: group=0x00, class=0x22 (electric energy sensor).
"""

import unittest
from pychonet.ElectricEnergySensor import ElectricEnergySensor


class MockECHONETAPIClient:
    """Mock API client for testing ElectricEnergySensor functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.64": {
                "instances": {
                    0x00: {  # EoJGC: sensor-related device group
                        0x22: {  # EoJCC: electric energy sensor
                            0x01: {  # Instance code
                                0x80: b"\x30",  # Operation status: on
                                0xE0: b"\x00\x03\x0d\x40",  # Cumulative energy: 200000 (0.001 kWh)
                                0xE1: b"\x00\x64",  # Medium-capacity instantaneous power: 100 W
                                0xE2: b"\x01\x2c",  # Small-capacity instantaneous power: 300 (0.1 W)
                                0xE3: b"\x00\x0a",  # Large-capacity instantaneous power: 10 (0.1 kW)
                                0xE4: b"\x00\x00\x27\x10",  # 24h cumulative log: 10000 (0.001 kWh)
                                0xE5: b"\x00\xac",  # Effective voltage: 172 V
                                0x9F: [
                                    0x80,
                                    0xE0,
                                    0xE1,
                                    0xE2,
                                    0xE3,
                                    0xE4,
                                    0xE5,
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


class TestElectricEnergySensor(unittest.IsolatedAsyncioTestCase):
    """Test cases for ElectricEnergySensor device class.

    Note: getMessage() returns raw bytes. Only update() with EPC_FUNCTIONS
    applies decoding to return formatted values.
    """

    async def test_getOperationStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = ElectricEnergySensor("192.168.1.64", api_connector)

        status = await sensor.getOperationStatus()
        self.assertEqual(status, b"\x30")

    async def test_getCumulativeElectricEnergy_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = ElectricEnergySensor("192.168.1.64", api_connector)

        energy = await sensor.getCumulativeElectricEnergy()
        self.assertEqual(energy, b"\x00\x03\x0d\x40")

    async def test_getMediumCapacityInstantaneousPower_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = ElectricEnergySensor("192.168.1.64", api_connector)

        power = await sensor.getMediumCapacityInstantaneousPower()
        self.assertEqual(power, b"\x00\x64")

    async def test_getEffectiveVoltageValue_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        sensor = ElectricEnergySensor("192.168.1.64", api_connector)

        voltage = await sensor.getEffectiveVoltageValue()
        self.assertEqual(voltage, b"\x00\xac")

    async def test_update_decodes_measurements(self):
        api_connector = MockECHONETAPIClient()
        sensor = ElectricEnergySensor("192.168.1.64", api_connector)

        self.assertEqual(await sensor.update(0xE0), 200000)
        self.assertEqual(await sensor.update(0xE1), 100)
        self.assertEqual(await sensor.update(0xE2), 300)
        self.assertEqual(await sensor.update(0xE3), 10)
        self.assertEqual(await sensor.update(0xE4), 10000)
        self.assertEqual(await sensor.update(0xE5), 172)

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        sensor = ElectricEnergySensor("192.168.1.64", api_connector)

        data = await sensor.update()
        self.assertEqual(data[0x80], "on")
        self.assertEqual(data[0xE0], 200000)
        self.assertEqual(data[0xE5], 172)


if __name__ == "__main__":
    unittest.main()
