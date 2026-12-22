"""Support for Owlet sensors."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .const import MONITORING_STATES, SLEEP_STATES
from .coordinator import OwletConfigEntry, OwletCoordinator
from .entity import OwletBaseEntity
from .session import SleepSession


@dataclass(kw_only=True)
class OwletSensorEntityDescription(SensorEntityDescription):
    """Represent the owlet sensor entity description."""

    available_during_charging: bool


SENSORS: tuple[OwletSensorEntityDescription, ...] = (
    OwletSensorEntityDescription(
        key="battery_percentage",
        translation_key="batterypercent",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="oxygen_saturation",
        translation_key="o2saturation",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        available_during_charging=False,
    ),
    OwletSensorEntityDescription(
        key="heart_rate",
        translation_key="heartrate",
        native_unit_of_measurement="bpm",
        state_class=SensorStateClass.MEASUREMENT,
        available_during_charging=False,
    ),
    OwletSensorEntityDescription(
        key="battery_minutes",
        translation_key="batterymin",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        state_class=SensorStateClass.MEASUREMENT,
        available_during_charging=False,
    ),
    OwletSensorEntityDescription(
        key="signal_strength",
        translation_key="signalstrength",
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="skin_temperature",
        translation_key="skintemp",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        available_during_charging=False,
    ),
    OwletSensorEntityDescription(
        key="movement",
        translation_key="movement",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        available_during_charging=False,
    ),
    OwletSensorEntityDescription(
        key="movement_bucket",
        translation_key="movementbucket",
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
        available_during_charging=False,
    ),
    OwletSensorEntityDescription(
        key="firmware_update_status",
        translation_key="firmware_update_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="base_firmware",
        translation_key="base_firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="sock_firmware",
        translation_key="sock_firmware",
        entity_category=EntityCategory.DIAGNOSTIC,
        available_during_charging=True,
    ),
    # Raw status codes from Owlet. What each value means isn't documented,
    # so they start disabled.
    OwletSensorEntityDescription(
        key="alert_paused_status",
        translation_key="alert_paused_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="alerts_mask",
        translation_key="alerts_mask",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="sock_connection",
        translation_key="sock_connection",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="base_battery_status",
        translation_key="base_battery_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="base_monitoring_status",
        translation_key="base_monitoring_status",
        entity_category=EntityCategory.DIAGNOSTIC,
        entity_registry_enabled_default=False,
        available_during_charging=True,
    ),
    OwletSensorEntityDescription(
        key="last_updated",
        translation_key="last_updated",
        device_class=SensorDeviceClass.TIMESTAMP,
        entity_category=EntityCategory.DIAGNOSTIC,
        available_during_charging=True,
    ),
)



@dataclass(kw_only=True)
class OwletSessionSensorEntityDescription(SensorEntityDescription):
    """Represent a sensor for the sock's sleep session."""

    value_fn: Callable[[SleepSession], StateType | datetime]


SESSION_SENSORS: tuple[OwletSessionSensorEntityDescription, ...] = (
    OwletSessionSensorEntityDescription(
        key="session_started",
        translation_key="session_started",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda session: session.started,
    ),
    OwletSessionSensorEntityDescription(
        key="session_ended",
        translation_key="session_ended",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda session: session.ended,
    ),
    OwletSessionSensorEntityDescription(
        key="time_asleep",
        translation_key="time_asleep",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda session: session.minutes("light_sleep", "deep_sleep"),
    ),
    OwletSessionSensorEntityDescription(
        key="time_awake",
        translation_key="time_awake",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda session: session.minutes("awake"),
    ),
    OwletSessionSensorEntityDescription(
        key="light_sleep_time",
        translation_key="light_sleep_time",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda session: session.minutes("light_sleep"),
    ),
    OwletSessionSensorEntityDescription(
        key="deep_sleep_time",
        translation_key="deep_sleep_time",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        value_fn=lambda session: session.minutes("deep_sleep"),
    ),
    OwletSessionSensorEntityDescription(
        key="wakings",
        translation_key="wakings",
        value_fn=lambda session: (
            session.wakings if session.started is not None else None
        ),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: OwletConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the owlet sensors from config entry."""

    coordinators = config_entry.runtime_data.values()

    sensors = []

    for coordinator in coordinators:
        sensors.extend([
            OwletSensor(coordinator, sensor)
            for sensor in SENSORS
            if sensor.key in coordinator.sock.properties
        ])

        if OwletSleepSensor.entity_description.key in coordinator.sock.properties:
            sensors.append(OwletSleepSensor(coordinator))
        if (
            OwletOxygenAverageSensor.entity_description.key
            in coordinator.sock.properties
        ):
            sensors.append(OwletOxygenAverageSensor(coordinator))
        if "charging" in coordinator.sock.properties:
            sensors.append(OwletMonitoringStateSensor(coordinator))
        if "sleep_state" in coordinator.sock.properties:
            sensors.extend(
                OwletSessionSensor(coordinator, description)
                for description in SESSION_SENSORS
            )

    async_add_entities(sensors)


class OwletSensor(OwletBaseEntity, SensorEntity):
    """Representation of an Owlet sensor."""

    def __init__(
        self,
        coordinator: OwletCoordinator,
        description: OwletSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description: OwletSensorEntityDescription = description
        self._attr_unique_id = f"{self.sock.serial}-{description.key}"

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        if self.entity_description.available_during_charging:
            return super().available
        return (
            super().available
            and not self.sock.properties.get("charging")
            and not self.coordinator.vitals_stale
        )

    @property
    def native_value(self) -> StateType | datetime:
        """Return sensor value."""

        return self.sock.properties.get(self.entity_description.key)


class OwletSleepSensor(OwletSensor):
    """Representation of an Owlet sleep sensor."""

    _attr_options = list(SLEEP_STATES.values())
    entity_description = OwletSensorEntityDescription(
        key="sleep_state",
        translation_key="sleepstate",
        device_class=SensorDeviceClass.ENUM,
        available_during_charging=False,
    )

    def __init__(
        self,
        coordinator: OwletCoordinator,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, self.entity_description)

    @property
    def native_value(self) -> StateType:
        """Return sensor value."""
        return SLEEP_STATES.get(self.sock.properties.get("sleep_state"), "unknown")


class OwletOxygenAverageSensor(OwletSensor):
    """Representation of an Owlet sleep sensor."""

    entity_description = OwletSensorEntityDescription(
        key="oxygen_10_av",
        translation_key="o2saturation10a",
        native_unit_of_measurement=PERCENTAGE,
        available_during_charging=False,
        state_class=SensorStateClass.MEASUREMENT,
    )

    def __init__(
        self,
        coordinator: OwletCoordinator,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, self.entity_description)

    @property
    def available(self) -> bool:
        """Return if entity is available."""
        # Owlet reports 255 until it has 10 minutes of readings.
        average = self.sock.properties.get("oxygen_10_av")
        return super().available and average is not None and 0 <= average <= 100


class OwletMonitoringStateSensor(OwletSensor):
    """What the sock is doing, in one state (ported from jlamendo/ha-sensor.owlet)."""

    _attr_options = MONITORING_STATES
    entity_description = OwletSensorEntityDescription(
        key="monitoring_state",
        translation_key="monitoring_state",
        device_class=SensorDeviceClass.ENUM,
        available_during_charging=True,
    )

    def __init__(
        self,
        coordinator: OwletCoordinator,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, self.entity_description)

    @property
    def native_value(self) -> str:
        """Return the monitoring state."""
        properties = self.sock.properties
        match properties.get("charging"):
            case 1:
                return "charging"
            case 2:
                return "charged"
        if self.coordinator.vitals_stale:
            return "stale"
        # Zero heart rate and oxygen with no low-reading alert means the sock
        # can't get a reading, even when Owlet hasn't set LOW_INTEG_READ.
        heart_rate = properties.get("heart_rate") or 0
        oxygen = properties.get("oxygen_saturation") or 0
        no_reading = heart_rate <= 0 and oxygen <= 0
        low_signal = properties.get("low_integrity_read") or (
            no_reading
            and not properties.get("low_heart_rate_alert")
            and not properties.get("low_oxygen_alert")
        )
        if low_signal and not properties.get("base_station_on"):
            return "base_station_off"
        if low_signal:
            return "low_signal"
        return "monitoring"


class OwletSessionSensor(OwletBaseEntity, SensorEntity):
    """A total for the sock's current or most recent sleep session."""

    entity_description: OwletSessionSensorEntityDescription

    def __init__(
        self,
        coordinator: OwletCoordinator,
        description: OwletSessionSensorEntityDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{self.sock.serial}-{description.key}"

    @property
    def native_value(self) -> StateType | datetime:
        """Return the session value."""
        return self.entity_description.value_fn(self.coordinator.session)
