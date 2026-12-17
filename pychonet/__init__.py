from pychonet.echonetapiclient import ECHONETAPIClient  # noqa
from pychonet.lib.eojx import EOJX_CLASS

from .version import __version__  # noqa: F401 (re-exported public API)
from .AutomaticEntranceDoor import AutomaticEntranceDoor
from .BathroomDryer import BathroomDryer
from .CeilingFan import CeilingFan
from .CO2Sensor import CO2Sensor
from .GasSensor import GasSensor
from .DistributionPanelMeter import DistributionPanelMeter
from .EchonetInstance import EchonetInstance
from .ElectricBlind import ElectricBlind
from .ElectricCurtain import ElectricCurtain
from .ElectricEnergyMeter import ElectricEnergyMeter
from .ElectricGate import ElectricGate
from .ElectricLock import ElectricLock
from .ElectricRainSlidingDoor import ElectricRainSlidingDoor
from .ElectricShutter import ElectricShutter
from .ElectricVehicleCharger import ElectricVehicleCharger
from .ElectricVehicleChargerDischarger import ElectricVehicleChargerDischarger
from .ElectricWaterHeater import ElectricWaterHeater
from .ElectricWindow import ElectricWindow
from .FloorHeater import FloorHeater
from .FuelCell import FuelCell
from .FrequencyRegulation import FrequencyRegulation
from .FirstAidSensor import FirstAidSensor
from .GasMeter import GasMeter
from .GeneralLighting import GeneralLighting
from .HomeAirCleaner import HomeAirCleaner
from .HomeAirConditioner import HomeAirConditioner
from .HomeSolarPower import HomeSolarPower
from .HotWaterGenerator import HotWaterGenerator
from .HybridWaterHeater import HybridWaterHeater
from .LightingSystem import LightingSystem
from .MultipleInputPCS import MultipleInputPCS
from .LowVoltageSmartElectricEnergyMeter import LowVoltageSmartElectricEnergyMeter
from .Refrigerator import Refrigerator
from .SingleFunctionLighting import SingleFunctionLighting
from .StorageBattery import StorageBattery
from .HumiditySensor import HumiditySensor
from .TemperatureSensor import TemperatureSensor
from .WaterFlowMeter import WaterFlowMeter
from .DistributedGeneratorElectricEnergyMeter import (
    DistributedGeneratorElectricEnergyMeter,
)
from .Electricthermos import ElectricThermos
from .CrimeSensor import CrimeSensor
from .EmergencyButton import EmergencyButton
from .CigaretteSensor import CigaretteSensor
from .VO2Sensor import VO2Sensor
from .DiffPressureSensor import DiffPressureSensor
from .AirSpeedSensor import AirSpeedSensor
from .FlameSensor import FlameSensor
from .WaterFlowSensor import WaterFlowSensor
from .OdorSensor import OdorSensor
from .ElectricEnergySensor import ElectricEnergySensor
from .CurrentSensor import CurrentSensor
from .BedPresenceSensor import BedPresenceSensor
from .MicromotionSensor import MicromotionSensor
from .PassageSensor import PassageSensor
from .OpenCloseSensor import OpenCloseSensor
from .ActivityAmountSensor import ActivityAmountSensor
from .HumanDetectionSensor import HumanDetectionSensor
from .RainSensor import RainSensor
from .CommercialShowcase import CommercialShowcase
from .DistributionPanelMeterController import DistributionPanelMeterController
from .CombinationMicrowaveOven import CombinationMicrowaveOven
from .ElectricHeater import ElectricHeater
from .ElectricStorageHeater import ElectricStorageHeater
from .FanHeater import FanHeater
from .FireSensor import FireSensor
from .RiceCooker import RiceCooker
from .VisitorSensor import VisitorSensor
from .MailingSensor import MailingSensor


def Factory(host, server, eojgc, eojcc, eojci=0x01):
    instance = None
    if eojgc in EOJX_CLASS:
        if eojcc in EOJX_CLASS[eojgc]:
            instance = f"{eojgc}-{eojcc}"

    """Factory Method"""
    instances = {
        f"{0x00}-{0x04}": FirstAidSensor,
        f"{0x00}-{0x08}": VisitorSensor,
        f"{0x00}-{0x0F}": MailingSensor,
        f"{0x00}-{0x19}": FireSensor,
        f"{0x00}-{0x1A}": CigaretteSensor,
        f"{0x00}-{0x1B}": CO2Sensor,
        f"{0x00}-{0x1C}": GasSensor,
        f"{0x00}-{0x1D}": VO2Sensor,
        f"{0x00}-{0x1E}": DiffPressureSensor,
        f"{0x00}-{0x1F}": AirSpeedSensor,
        f"{0x00}-{0x20}": OdorSensor,
        f"{0x00}-{0x21}": FlameSensor,
        f"{0x00}-{0x22}": ElectricEnergySensor,
        f"{0x00}-{0x23}": CurrentSensor,
        f"{0x00}-{0x25}": WaterFlowSensor,
        f"{0x00}-{0x26}": MicromotionSensor,
        f"{0x00}-{0x27}": PassageSensor,
        f"{0x00}-{0x07}": HumanDetectionSensor,
        f"{0x00}-{0x28}": BedPresenceSensor,
        f"{0x00}-{0x29}": OpenCloseSensor,
        f"{0x00}-{0x2A}": ActivityAmountSensor,
        f"{0x00}-{0x12}": HumiditySensor,
        f"{0x00}-{0x11}": TemperatureSensor,
        f"{0x01}-{0x30}": HomeAirConditioner,
        f"{0x01}-{0x35}": HomeAirCleaner,
        f"{0x01}-{0x3A}": CeilingFan,
        f"{0x01}-{0x42}": ElectricHeater,
        f"{0x01}-{0x43}": FanHeater,
        f"{0x01}-{0x55}": ElectricStorageHeater,
        f"{0x02}-{0x60}": ElectricBlind,
        f"{0x02}-{0x61}": ElectricShutter,
        f"{0x02}-{0x62}": ElectricCurtain,
        f"{0x02}-{0x63}": ElectricRainSlidingDoor,
        f"{0x02}-{0x64}": ElectricGate,
        f"{0x02}-{0x65}": ElectricWindow,
        f"{0x02}-{0x66}": AutomaticEntranceDoor,
        f"{0x02}-{0x6B}": ElectricWaterHeater,
        f"{0x02}-{0x6F}": ElectricLock,
        f"{0x02}-{0x72}": HotWaterGenerator,
        f"{0x02}-{0x73}": BathroomDryer,
        f"{0x02}-{0x79}": HomeSolarPower,
        f"{0x02}-{0x7B}": FloorHeater,
        f"{0x02}-{0x7C}": FuelCell,
        f"{0x02}-{0x7D}": StorageBattery,
        f"{0x02}-{0xA1}": ElectricVehicleCharger,
        f"{0x02}-{0x7E}": ElectricVehicleChargerDischarger,
        f"{0x02}-{0x80}": ElectricEnergyMeter,
        f"{0x02}-{0x81}": WaterFlowMeter,
        f"{0x02}-{0x82}": GasMeter,
        f"{0x02}-{0x87}": DistributionPanelMeter,
        f"{0x02}-{0x88}": LowVoltageSmartElectricEnergyMeter,
        f"{0x02}-{0x8E}": DistributedGeneratorElectricEnergyMeter,
        f"{0x02}-{0x90}": GeneralLighting,
        f"{0x02}-{0x91}": SingleFunctionLighting,
        f"{0x02}-{0xA3}": LightingSystem,
        f"{0x02}-{0xA5}": MultipleInputPCS,
        f"{0x02}-{0xA6}": HybridWaterHeater,
        f"{0x02}-{0xA7}": FrequencyRegulation,
        f"{0x03}-{0xB2}": ElectricThermos,
        f"{0x03}-{0xB7}": Refrigerator,
        f"{0x03}-{0xB8}": CombinationMicrowaveOven,
        f"{0x03}-{0xBB}": RiceCooker,
        f"{0x00}-{0x02}": CrimeSensor,
        f"{0x00}-{0x13}": RainSensor,
        f"{0x00}-{0x03}": EmergencyButton,
        f"{0x03}-{0xCE}": CommercialShowcase,
        f"{0x05}-{0xFF}": DistributionPanelMeterController,
        None: None,
    }
    instance_object = instances.get(instance, None)
    if instance_object is not None:
        return instance_object(host, server, eojci)

    return EchonetInstance(host, eojgc, eojcc, eojci, server)
