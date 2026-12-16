"""Unit tests for ElectricVehicleChargerDischarger (V2G) ECHONET device class.

EOJ: group=0x02, class=0x7E (electric vehicle charger/discharger).
"""

import unittest
from pychonet.ElectricVehicleChargerDischarger import (
    ElectricVehicleChargerDischarger,
)


class MockECHONETAPIClient:
    """Mock API client for testing ElectricVehicleChargerDischarger.

    GETMAP includes 1-element-free plain decoder EPCs (0xC5, 0xD3) and
    dict-mapped EPCs (0xC7, 0xDA) so update() covers both paths.
    """

    def __init__(self):
        self._state = {
            "192.168.1.69": {
                "instances": {
                    0x02: {  # EoJGC: housing/facility-related device group
                        0x7E: {  # EoJCC: EV charger/discharger (V2G)
                            0x01: {  # Instance code
                                0x80: b"\x30",  # Operation status: on
                                0xC5: b"\x00\x00\x1f\x40",  # Rated charge capacity: 8000 W
                                0xC7: b"\x43",  # Status: chargeable and dischargeable
                                0xD3: b"\xff\xff\xff\x38",  # Instantaneous power: -200 W (discharging)
                                0xDA: b"\x42",  # Operation mode: Charge
                                0xE6: b"\x00\x32",  # Vehicle ID: 50
                                0x9F: [0x80, 0xC5, 0xC7, 0xD3, 0xDA, 0xE6],  # GETMAP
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


class TestElectricVehicleChargerDischarger(unittest.IsolatedAsyncioTestCase):
    """Test cases for ElectricVehicleChargerDischarger device class.

    Note: getMessage() returns raw bytes. Only update() with EPC_FUNCTIONS
    applies decoding to return formatted values.
    """

    async def test_getOperationStatus_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        status = await charger.getOperationStatus()
        self.assertEqual(status, b"\x30")

    async def test_setOperationStatus(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        result = await charger.setOperationStatus(0x31)  # off
        self.assertTrue(result)

    async def test_getRatedChargeCapacity_returns_bytes(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        capacity = await charger.getRatedChargeCapacity()
        self.assertEqual(capacity, b"\x00\x00\x1f\x40")

    async def test_getVehicleConnectionAndChargeableDischargeableStatus_returns_bytes(
        self,
    ):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        status = await charger.getVehicleConnectionAndChargeableDischargeableStatus()
        self.assertEqual(status, b"\x43")

    async def test_setOperationModeSetting(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        result = await charger.setOperationModeSetting(0x43)  # Discharge
        self.assertTrue(result)

    async def test_update_decodes_status_dicts(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        self.assertEqual(await charger.update(0xC7), "Chargeable and Dischargeable")
        self.assertEqual(await charger.update(0xDA), "Charge")

    async def test_update_decodes_unsigned_and_signed_values(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        self.assertEqual(await charger.update(0xC5), 8000)  # rated capacity
        self.assertEqual(await charger.update(0xD3), -200)  # discharging (signed)
        self.assertEqual(await charger.update(0xE6), 50)  # vehicle ID

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        charger = ElectricVehicleChargerDischarger("192.168.1.69", api_connector)

        data = await charger.update()
        self.assertEqual(data[0x80], "on")
        self.assertEqual(data[0xC5], 8000)
        self.assertEqual(data[0xC7], "Chargeable and Dischargeable")
        self.assertEqual(data[0xD3], -200)


if __name__ == "__main__":
    unittest.main()
