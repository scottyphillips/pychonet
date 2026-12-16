"""Unit tests for CombinationMicrowaveOven ECHONET device class.

EOJ: group=0x03, class=0xB8 (combination microwave oven / electronic oven).

The class exposes no convenience methods beyond the base EchonetInstance
API, so coverage focuses on the module-level decoder functions and on
EPC_FUNCTIONS decoding via update().
"""

import unittest
from pychonet.CombinationMicrowaveOven import (
    CombinationMicrowaveOven,
    _accessories_bitmap,
    _chamber_temperature,
    _food_temperature,
    _hh_mm_ss,
    _microwave_power,
    _prompt_messages,
    _two_stage_duration,
    _two_stage_power,
)


class MockECHONETAPIClient:
    """Mock API client for testing CombinationMicrowaveOven functionality."""

    def __init__(self):
        self._state = {
            "192.168.1.70": {
                "instances": {
                    0x03: {  # EoJGC: cooking/housework-related device group
                        0xB8: {  # EoJCC: combination microwave oven
                            0x01: {  # Instance code
                                0xB0: b"\x42",  # Door: closed
                                0xB1: b"\x41",  # Heating status: heating
                                0xE0: b"\x41",  # Heating mode: microwave
                                0xE3: b"\x00\xc8",  # Chamber temperature: 20.0 C
                                0xE5: b"\x00\x02\x1e",  # Heating time: 00:02:30
                                0x9F: [0xB0, 0xB1, 0xE0, 0xE3, 0xE5],  # GETMAP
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


class TestCombinationMicrowaveOvenDecoders(unittest.TestCase):
    """Direct tests for the module-level EPC decoder functions."""

    def test_chamber_temperature(self):
        self.assertEqual(_chamber_temperature(b"\x00\xc8"), 20.0)
        self.assertEqual(_chamber_temperature(b"\xff\x9c"), -10.0)
        self.assertEqual(_chamber_temperature(b"\x80\x01"), "auto")
        self.assertIsNone(_chamber_temperature(b"\x80\x02"))

    def test_food_temperature(self):
        self.assertEqual(_food_temperature(b"\x01\x2c"), 30.0)
        self.assertIsNone(_food_temperature(b"\x80\x02"))

    def test_hh_mm_ss(self):
        # NOTE: _hh_mm_ss reads each byte as a plain integer, not BCD.
        self.assertEqual(_hh_mm_ss(b"\x00\x01\x1e"), "00:01:30")
        self.assertEqual(_hh_mm_ss(b"\x01\x02\x03"), "01:02:03")

    def test_microwave_power(self):
        self.assertEqual(_microwave_power(b"\x02\xbc"), 700)
        self.assertIsNone(_microwave_power(b"\xff\xfe"))  # not specified

    def test_prompt_messages(self):
        edt = b"\x01\x32\xff\xff\xff\xff\xff\xff"
        self.assertEqual(_prompt_messages(edt), [{"code": 1, "timing_pct": 50}])
        self.assertIsNone(_prompt_messages(b"\xff" * 8))

    def test_accessories_bitmap(self):
        self.assertEqual(_accessories_bitmap(b"\x00\x05"), 5)

    def test_two_stage_duration(self):
        edt = b"\x00\x01\x1e\x00\x02\x00"
        self.assertEqual(
            _two_stage_duration(edt),
            {"first": "00:01:30", "second": "00:02:00"},
        )

    def test_two_stage_power(self):
        self.assertEqual(
            _two_stage_power(b"\x02\xbc\x01\x2c"),
            {"first_W": 700, "second_W": 300},
        )
        self.assertEqual(
            _two_stage_power(b"\xff\xfe\x01\x2c"),
            {"first_W": None, "second_W": 300},
        )


class TestCombinationMicrowaveOvenUpdate(unittest.IsolatedAsyncioTestCase):
    """EPC_FUNCTIONS decoding through update()."""

    async def test_update_decodes_statuses(self):
        api_connector = MockECHONETAPIClient()
        oven = CombinationMicrowaveOven("192.168.1.70", api_connector)

        self.assertEqual(await oven.update(0xB0), "closed")
        self.assertEqual(await oven.update(0xB1), "heating")
        self.assertEqual(await oven.update(0xE0), "microwave")

    async def test_update_decodes_temperature_and_time(self):
        api_connector = MockECHONETAPIClient()
        oven = CombinationMicrowaveOven("192.168.1.70", api_connector)

        self.assertEqual(await oven.update(0xE3), 20.0)
        self.assertEqual(await oven.update(0xE5), "00:02:30")

    async def test_update_full_dict(self):
        api_connector = MockECHONETAPIClient()
        oven = CombinationMicrowaveOven("192.168.1.70", api_connector)

        data = await oven.update()
        self.assertEqual(data[0xB0], "closed")
        self.assertEqual(data[0xE3], 20.0)


if __name__ == "__main__":
    unittest.main()
