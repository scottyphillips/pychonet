"""Device objects and property tables from Appendix Release R rev.4 and MRA 1.4.0."""

import json
import unittest
from collections import defaultdict
from importlib.resources import files

from pychonet import (
    ActivityAmountSensor,
    DistributedGeneratorElectricEnergyMeter,
    Factory,
    FrequencyRegulation,
    MicromotionSensor,
)
from pychonet.ElectricStorageHeater import ElectricStorageHeater
from pychonet.RiceCooker import RiceCooker
from pychonet.lib.const import ENL_GETMAP, ENL_SETMAP, GET, SETC
from pychonet.lib.eojx import EOJX_CLASS
from pychonet.lib.epc import EPC_CODE
from pychonet.lib.epc_functions import EPC_SUPER_FUNCTIONS
from pychonet.lib.functions import buildEchonetMsg, decodeEchonetMsg, preparePayload

HOST = "192.0.2.10"


class RecordingClient:
    """Answer every request from the cached state and record what was sent."""

    def __init__(self):
        instances = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))
        self._state = {HOST: {"instances": instances}}
        self.requests = []

    async def echonetMessage(self, host, eojgc, eojcc, eojci, esv, opc):
        self.requests.append((esv, opc))
        return True


def device(device_class_or_eoj, properties, settable=()):
    """Create a device whose cache holds ``properties`` and advertises them as readable."""
    api = RecordingClient()
    if isinstance(device_class_or_eoj, int):
        eoj = device_class_or_eoj
        instance = Factory(HOST, api, eoj >> 8, eoj & 0xFF)
    else:
        instance = device_class_or_eoj(HOST, api)
    instance._epc_data.update(properties)
    instance._epc_data[ENL_GETMAP] = list(properties)
    instance._epc_data[ENL_SETMAP] = list(settable)
    return instance, api


def encoded(instance, esv, opc):
    """Return the OPC list as it appears on the wire."""
    payload = preparePayload(
        1, instance._eojgc, instance._eojcc, instance._eojci, esv, opc
    )
    return decodeEchonetMsg(buildEchonetMsg(payload))["OPC"]


class TestDeviceAppendix(unittest.IsolatedAsyncioTestCase):
    async def test_distributed_generator_reads_latest_energy_properties(self):
        count = bytes.fromhex("00003039")
        no_data = bytes.fromhex("fffffffe")
        history = b"\x00\x01" + count + no_data * 47
        timestamp = bytes.fromhex("07ea 0b 1a 0c 1e 00")
        meter, _api = device(
            0x028E,
            {
                0xA0: count,
                0xA1: history,
                0xA2: timestamp + count,
                0xB4: no_data,
                0xB6: b"\xff\xff" + no_data * 48,
                0xB7: timestamp + no_data,
                0xD4: b"\x02",
                0xD7: b"\x03",
                0xD8: b"\xff",
                0xD9: b"\x07",
                0xE0: count,
                0xE4: no_data,
            },
        )
        self.assertIsInstance(meter, DistributedGeneratorElectricEnergyMeter)

        self.assertEqual(
            await meter.update(),
            {
                0xA0: 12345,
                0xA1: {"day": 1, "readings_48_half_hourly": [12345] + [None] * 47},
                0xA2: {"time": "2026-11-26T12:30:00", "electric_energy": 12345},
                0xB4: None,
                0xB6: {"day": None, "readings_48_half_hourly": [None] * 48},
                0xB7: {"time": "2026-11-26T12:30:00", "electric_energy": None},
                0xD4: 0.01,
                0xD7: "n3",
                0xD8: "other",
                0xD9: "n7",
                0xE0: 12345,
                0xE4: None,
            },
        )
        self.assertEqual(await meter.update(0xE4, no_request=True), None)
        meter._epc_data[0xE4] = count
        self.assertEqual(await meter.update(0xE4, no_request=True), 12345)
        new_epcs = set(range(0xA0, 0xAC)) | set(range(0xB0, 0xB8)) | {0xD7, 0xD8, 0xD9}
        self.assertTrue(new_epcs <= EPC_CODE[0x02][0x8E].keys())
        self.assertTrue(new_epcs <= meter.EPC_FUNCTIONS.keys())

    async def test_frequency_regulation_decodes_history_and_settings(self):
        timestamp = bytes.fromhex("07ea 0b 1a 0c 1e")
        power = bytes.fromhex("0000002a fffffff6 7ffffffe 80000000 7fffffff")
        regulator, api = device(
            0x02A7,
            {
                0x98: timestamp[:4],
                0xC8: b"\x30",
                0xC9: timestamp[4:] + b"\x05",
                0xCA: b"\x01",
                0xCB: b"\x00\x01\x00\x0a" + timestamp * 2,
                0xCC: b"\x31",
                0xCD: timestamp,
                0xCE: timestamp + power + b"\x00" * (55 * 4),
                0xD0: b"\x07\xd0",
                0xD1: b"\x02\x79\x01",
                0xD5: b"\x01\x03\x80\x02",
            },
            settable=(0xCD,),
        )
        self.assertIsInstance(regulator, FrequencyRegulation)
        self.assertEqual(EOJX_CLASS[0x02][0xA7], "Frequency regulation")

        self.assertEqual(
            await regulator.update(),
            {
                0x98: "2026:11:26",
                0xC8: "on",
                0xC9: "12:30:05",
                0xCA: "time synchronization successful",
                0xCB: {
                    "stored_entries": 1,
                    "capacity": 10,
                    "oldest": "2026-11-26T12:30",
                    "latest": "2026-11-26T12:30",
                },
                0xCC: "disabled",
                0xCD: "2026-11-26T12:30",
                0xCE: {
                    "time": "2026-11-26T12:30",
                    "readings_w": [42, -10, None, None, None] + [0] * 55,
                },
                0xD0: 20_000,
                0xD1: "027901",
                0xD5: {"available_modes": 0x0103, "active_modes": 0x8002},
            },
        )

        new_timestamp = bytes.fromhex("07ea 0b 19 01 02")
        self.assertTrue(
            await regulator.setMessage(0xCD, int.from_bytes(new_timestamp, "big"), 6)
        )
        esv, opc = api.requests[-1]
        self.assertEqual(esv, SETC)
        self.assertEqual(
            encoded(regulator, esv, opc),
            [
                {"EPC": 0xCD, "PDC": 6, "EDT": new_timestamp},
            ],
        )
        regulator._epc_data[0xCD] = new_timestamp
        self.assertEqual(
            await regulator.update(0xCD, no_request=True), "2026-11-25T01:02"
        )

    def test_fault_description_recognizes_combined_codes(self):
        decode = EPC_SUPER_FUNCTIONS[0x89]
        self.assertEqual(
            decode(b"\x03\xe9")["fault classification"], "Repair location unknown"
        )
        self.assertEqual(
            decode(b"\x03\xff")["fault classification"],
            "Recovery method or fault location unknown",
        )
        self.assertEqual(
            decode(b"\x10\x07"),
            {
                "fault classification": "Recover operation no required",
                "error code": 0x10,
            },
        )

    def test_current_date_setting_is_decoded_for_every_device(self):
        decode = EPC_SUPER_FUNCTIONS[0x98]
        self.assertEqual(decode(bytes.fromhex("07ea 0b 1a")), "2026:11:26")
        self.assertIsNone(decode(b"\x07\xea\x0b"))


class TestExistingDeviceCoverage(unittest.IsolatedAsyncioTestCase):
    def test_property_catalog_includes_mra_and_appendix_entries(self):
        devices = files("pychonet").joinpath("mraData").joinpath("devices")
        for source in devices.iterdir():
            if not source.name.endswith(".json"):
                continue
            contents = json.loads(source.read_text(encoding="utf-8"))
            eoj = int(contents["eoj"], 16)
            eoj = 0x000D if eoj == 0x00D0 else eoj
            epcs = {int(item["epc"], 16) for item in contents["elProperties"]}
            with self.subTest(eoj=hex(eoj)):
                self.assertTrue(epcs <= EPC_CODE[eoj >> 8][eoj & 0xFF].keys())
        self.assertNotIn(0xD0, EPC_CODE[0x00])
        self.assertEqual(EPC_CODE[0x01][0x5A][0xC2], "Measured supply air temperature")
        self.assertEqual(EPC_CODE[0x03][0xD5][0xEF], "Used water volume")
        self.assertIn(0xE2, EPC_CODE[0x05][0xFB])
        self.assertTrue({0xC0, 0xC1, 0xC2, 0xC3} <= EPC_CODE[0x00][0x05].keys())

    async def test_existing_scalar_decoders_accept_their_declared_arguments(self):
        charger, _ = device(0x02A1, {0xC5: b"\x00\x00\x32\xc8"})
        meter, _ = device(0x0288, {0xE1: b"\xff"})
        self.assertEqual(await charger.update(0xC5), 13000)
        self.assertIsNone(await meter.update(0xE1))

    async def test_storage_heater_reads_signed_temperatures_and_status(self):
        heater, _ = device(
            ElectricStorageHeater,
            {
                0xBB: b"\xfb",
                0xBE: b"\x7e",
                0xC2: b"\xff\xf6",
                0xA1: b"\x32",
                0xC0: b"\x30",
                0xC7: b"\x31",
            },
        )
        self.assertEqual(
            await heater.update(),
            {
                0xBB: -5,
                0xBE: None,
                0xC2: -10,
                0xA1: "weak",
                0xC0: "on",
                0xC7: "Without fan",
            },
        )

    async def test_rice_cooker_reports_cooking_and_removal_states(self):
        cooker, _ = device(
            RiceCooker,
            {
                0xB0: b"\x42",
                0xB1: b"\x43",
                0xE5: b"\x41",
                0xE6: b"\x42",
            },
        )
        self.assertEqual(
            await cooker.update(),
            {
                0xB0: "closed",
                0xB1: "Rice cooking in progress",
                0xE5: "Removed",
                0xE6: "Installed",
            },
        )

    async def test_micromotion_writes_two_byte_sampling_properties(self):
        sensor, api = device(MicromotionSensor, {}, (0xB2, 0xBC, 0xBD))
        for epc, setter in (
            (0xB2, sensor.setDetectionCounter),
            (0xBC, sensor.setSamplingCount),
            (0xBD, sensor.setSamplingCycle),
        ):
            self.assertTrue(await setter(1000))
            esv, opc = api.requests[-1]
            self.assertEqual(
                encoded(sensor, esv, opc),
                [
                    {"EPC": epc, "PDC": 2, "EDT": b"\x03\xe8"},
                ],
            )

    async def test_activity_sensor_reads_standard_properties(self):
        sensor, api = device(
            ActivityAmountSensor,
            {
                0xE0: b"\x33",
                0xE1: b"\x00\x80",
                0xE2: b"\x34",
            },
        )
        self.assertEqual(await sensor.getActivityAmountLevel2(), b"\x34")
        self.assertEqual(await sensor.getMaximumNumberOfHumanBodyIds(), b"\x00\x80")
        self.assertEqual(await sensor.getMeasuredActivityAmount(), b"\x33")
        self.assertEqual(
            [opc[0]["EPC"] for esv, opc in api.requests], [0xE2, 0xE1, 0xE0]
        )
        self.assertTrue(all(esv == GET for esv, _opc in api.requests))
        self.assertEqual(
            await sensor.update(), {0xE0: 0x33, 0xE1: 128, 0xE2: "level-4"}
        )


if __name__ == "__main__":
    unittest.main()
