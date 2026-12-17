from datetime import datetime
from typing import Any, Union
from pychonet.lib.const import MANUFACTURERS

# Data States
DATA_STATE_ON = "on"
DATA_STATE_OFF = "off"
DATA_STATE_LOCK = "locked"
DATA_STATE_UNLOCK = "unlocked"
DATA_STATE_OPEN = "open"
DATA_STATE_CLOSE = "closed"
DATA_STATE_STOP = "stop"
DATA_STATE_FULLY_OPEN = "fullyopen"
DATA_STATE_OPENING = "opening"
DATA_STATE_CLOSING = "closing"

# Like switch type
DICT_41_ON_OFF = {0x41: DATA_STATE_ON, 0x42: DATA_STATE_OFF}
DICT_41_YES_NO = {0x41: "yes", 0x42: "no"}
DICT_41_AUTO_NONAUTO = {0x41: "auto", 0x42: "non-auto"}
DICT_41_AUTO_STANDARD = {0x41: "auto", 0x42: "standard"}
DICT_41_UNLOCK_LOCK = {0x42: DATA_STATE_UNLOCK, 0x41: DATA_STATE_LOCK}
DICT_41_OPEN_CLOSED = {0x41: DATA_STATE_OPEN, 0x42: DATA_STATE_CLOSE}
DICT_41_ENABLED_DISABLED = {0x41: "enabled", 0x42: "disabled"}
DICT_41_AVAILABLE_NOT_AVAILABLE = {0x41: "available", 0x42: "not available"}
DICT_41_HEATING_NOT_HEATING = {0x41: "heating", 0x42: "not heating"}
DICT_41_PERMITTED_PROHIBITED = {0x41: "permitted", 0x42: "prohibited"}
DICT_41_EMPTY_OR_NOT = {0x41: "not empty", 0x42: "empty"}
DICT_30_TRUE_FALSE = {0x30: True, 0x31: False}
DICT_30_ON_OFF = {0x30: DATA_STATE_ON, 0x31: DATA_STATE_OFF}
DICT_30_OPEN_CLOSED = {0x30: DATA_STATE_OPEN, 0x31: DATA_STATE_CLOSE}
TIME_SYNCHRONIZATION_STATUS = {
    0x00: "no time synchronization",
    0x01: "time synchronization successful",
    0x02: "time synchronization failed",
    0xFF: "time synchronization not implemented",
}

# Lighting type enums (used by CommercialShowcase, etc.)
# EPC values with release I and later specifications
DICT_LIGHTINGTYPE_40TO43 = {
    0x40: "other",
    0x41: "led",
    0x42: "fluorescentLamp",
    0x43: "incandescentBulb",
}

# Like select type
DICT_41_AUTO_8_SPEEDS = {
    0x41: "auto",
    0x31: "minimum",
    0x32: "low",
    0x33: "medium-low",
    0x34: "medium",
    0x35: "medium-high",
    0x36: "high",
    0x37: "very-high",
    0x38: "max",
}

DICT_41_LOW_MID_HIGH = {
    0x41: "low",
    0x42: "medium",
    0x43: "high",
}

DICT_41_NORMAL_QUICK_STANDBY = {
    0x41: "normal",
    0x42: "quick",
    0x43: "standby",
}

DICT_41_ENABLED_DISABLED_TEMPDISABLED = {
    0x41: "enabled",
    0x42: "disabled",
    0x43: "temporarily_disabled",
}

DICT_41_AUTO_8_LEVELS = {
    0x41: "auto",
    0x31: "level-1",
    0x32: "level-2",
    0x33: "level-3",
    0x34: "level-4",
    0x35: "level-5",
    0x36: "level-6",
    0x37: "level-7",
    0x38: "level-8",
}

DICT_31_8_LEVELS = {
    0x31: "level-1",
    0x32: "level-2",
    0x33: "level-3",
    0x34: "level-4",
    0x35: "level-5",
    0x36: "level-6",
    0x37: "level-7",
    0x38: "level-8",
}


def _swap_dict(d: dict):
    return {v: k for k, v in d.items()}


# ------------ EPC GENERIC FUNCTIONS -------
def _int(edt, values: dict = {}, non_value: Any = "Invalid setting"):  # unsigned int
    data_int = int.from_bytes(edt, "big")
    if len(values):
        return values.get(data_int, non_value)
    else:
        return int.from_bytes(edt, "big")


def _unsigned_long(
    edt, values: dict = {}, non_value: Any = "Invalid setting"
):  # unsigned long
    data_long = int.from_bytes(edt, "big")
    if len(values):
        return values.get(data_long, non_value)
    else:
        return data_long


def _unsigned_short(
    edt, values: dict = {}, non_value: Any = "Invalid setting"
):  # unsigned short
    data_short = int.from_bytes(edt, "big")
    if len(values):
        return values.get(data_short, non_value)
    else:
        return data_short


def _signed_long(
    edt, values: dict = {}, non_value: Any = "Invalid setting"
):  # signed long
    data_long = int.from_bytes(edt, byteorder="big", signed=True)
    if len(values):
        return values.get(data_long, non_value)
    else:
        return data_long


def _call_int(data: Union[bytes, list]):
    if isinstance(data, list):
        if len(data) == 3:
            return _int(data[0], data[1], data[2])
        elif len(data) == 2:
            return _int(data[0], data[1])
        else:
            return _int(data[0])
    else:
        return _int(data)


def _signed_int(edt):  # signed ints
    return int.from_bytes(edt, byteorder="big", signed=True)


def _hh_mm(edt):  # basic time unit
    hh = int.from_bytes(edt[0:1], "big")
    mm = str(int.from_bytes(edt[1:2], "big")).zfill(2)
    return f"{hh}:{mm}"


def _hh_mm_ss(edt):
    if len(edt) != 3:
        return None
    hour, minute, second = edt
    return f"{hour:02d}:{minute:02d}:{second:02d}"


def _yyyy_mm_dd(edt):
    if len(edt) != 4:
        return None
    year = _int(edt[:2])
    month, day = edt[2:]
    return f"{year:04d}:{month:02d}:{day:02d}"


def _date_time(edt):
    """Decode a four-byte date and a time in hours, minutes and optional seconds."""
    if len(edt) not in (6, 7):
        return None
    try:
        timestamp = datetime(_int(edt[:2]), *edt[2:])
    except ValueError:
        return None
    return timestamp.isoformat(timespec="minutes" if len(edt) == 6 else "seconds")


def _to_string(edt):
    return edt.decode("utf-8")


def _null_padded_optional_string(edt):
    return (
        edt.decode("utf-8").rstrip("\0") if edt is not None and len(edt) > 0 else None
    )


# Check status of Echonnet Instance
# ----------------- EPC SUPER FUNCTIONS -----------------------------
def _0080(edt):
    return _int(edt, DICT_30_ON_OFF)


def _009X(edt):
    payload = []
    # Rule A: Less than 16 properties - simple sequential list
    if len(edt) < 17:
        for i in range(1, len(edt)):
            payload.append(edt[i])
        return payload
    # Rule B: 16 or more properties - bitmask
    for i in range(1, len(edt)):
        code = i - 1
        binary = "{0:08b}".format(edt[i])[::-1]
        for j in range(0, 8):
            if binary[j] == "1":
                EPC = (j + 8) * 0x10 + code
                payload.append(EPC)
    return payload


def _0083(edt, host=None):  # UID
    if edt is not None:
        if len(edt) > 1:
            ops_value = edt[1:].hex()
        else:
            if host is not None:
                digits = host.split(".")
                ops_value = digits[2].zfill(3) + digits[3].zfill(3)
            else:
                ops_value = None
        return ops_value
    return None


def _0089(edt):
    if edt is not None and len(edt) == 2:
        err_dict = {
            0x00: "No fault",
            0x01: "Faults that can be recovered from by turning off the power switch and turning it on again or withdrawing and re-inserting the power plug.",
            0x02: "Faults that can be recovered from by pressing the reset button.",
            0x03: "Faults that can be recovered from by changing the way the device is mounted or opening/closing a lid or door.",
            0x04: "Faults that can be recovered from by supplying fuel, water, air, etc.",
            0x05: "Faults that can be recovered from by cleaning the device (filter etc.)",
            0x06: "Faults that can be recovered from by changing the battery or cell.",
            0x07: "Recover operation no required",
            0x08: "Unknown (reserved for future use)",
            0x09: "User-definable domain",
        }
        errcode, general_code = edt
        fault_code = _int(edt)
        if fault_code == 0x03E9:
            err = "Repair location unknown"
        elif fault_code == 0x03FF:
            err = "Recovery method or fault location unknown"
        else:
            err = err_dict.get(general_code, "Faults that require repair")
    else:
        err = None
        errcode = None
    return {"fault classification": err, "error code": errcode}


def _008A(edt):  # manufacturer
    id = int.from_bytes(edt, "big")
    if id in MANUFACTURERS.keys():
        return MANUFACTURERS[id]
    return id


def _009A(edt):  # cumulative runtime
    if len(edt) > 1:
        value = int.from_bytes(edt[1:], "big")
        time_period_multiplier = 0
        if edt[0] == 0x41:
            time_period_multiplier = 1  # measurement is in seconds
        elif edt[0] == 0x42:
            time_period_multiplier = 60  # measurement is in minutes
        elif edt[0] == 0x43:
            time_period_multiplier = 3600  # measurement is in hours
        elif edt[0] == 0x44:
            time_period_multiplier = 3600 * 24  # measurement is in days
        return value * time_period_multiplier
    return None


EPC_SUPER_FUNCTIONS = {
    0x80: [_int, DICT_30_ON_OFF],
    0x83: _0083,
    0x84: _int,
    0x85: _int,
    0x88: [_int, DICT_41_ON_OFF],
    0x89: _0089,
    0x8A: _008A,
    0x8C: _null_padded_optional_string,
    0x8F: [_int, DICT_41_ON_OFF],
    0x97: _hh_mm,
    0x98: _yyyy_mm_dd,
    0x9A: _009A,
    0x9D: _009X,
    0x9E: _009X,
    0x9F: _009X,
}
