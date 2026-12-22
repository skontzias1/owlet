import logging
from logging import Logger
import json
import datetime
import time
from .api import OwletAPI, TokenDict, SockData
from .const import PROPERTIES, VITALS_3, VITALS_2, PropertyKey, Properties
from typing import Union, TypedDict, NotRequired, Any, Optional

logger: Logger = logging.getLogger(__package__)


def _convert(data_type: type, value: Any) -> Any:
    """Convert a raw value, or return None when it is missing or unreadable.

    One bad value (Owlet can send null movement or a "bad" signal strength)
    must not fail the whole poll.
    """
    if value is None:
        return None
    try:
        return data_type(value)
    except (TypeError, ValueError):
        logger.debug("Cannot convert %r to %s", value, data_type.__name__)
        return None


class PropertiesDict(TypedDict):
    raw_properties: dict[str, dict[str, Any]]
    properties: Properties
    tokens: NotRequired[TokenDict]


class Sock:
    """Class representing a Owlet sock device.

    Attributes
    ----------
    name : str
        The product name
    mode: str
        the product model
    serial : str
        the serial number of the device
    oem_model : str
        The oem model of the device
    sw_version : str
        The software version of the device
    mac : str
        The mac address the device
    lan_ip : str
        The current lan ip address of the device
    connection_status : str
        The current connection status of the device
    device_type : str
        The device type
    manuf_model : str
        The manunfacturer's model number
    api : OwletAPI
        The current OwletAPI object being used to call the Owlet API
    raw_properties : dict
        A dictionionary containing the raw response from the device properties api call
    properties : dict
        A formatted, cut down version of the current device properties

    Methods
    -------
    get_property:
        returns a specific property for the device
    get_properties:
        returns all the properties for the current device
    normalise_properties:
        takes the raw_properties and strips out only the most important properties making the dict object smaller and easier to use
    update_properties
        uses the OwletAPI object to call the Owlet server and return the current properties of the device.

    """

    def __init__(
        self,
        api: OwletAPI,
        data: SockData,
    ) -> None:
        """Constructs an Owlet sock object representing the owlet sock device.

        Parameters
        ----------
        api (OwletAPI):OwletAPI object used to call the Owlet API
        data (dict):Data returned from the Owlet API showing the details of the sock

        """
        self._api = api
        self._name: str = data.get("product_name", "Owlet Baby Monitors")
        self._model: str = data.get("model", "")
        self._serial: str = data.get("dsn", "Unknown")
        self._oem_model: str = data.get("oem_model", "Unknown")
        self._sw_version: str = data.get("sw_version", "Unknown")
        self._mac: str = data.get("mac", "")
        self._lan_ip: str = data.get("lan_ip", "")
        self._connection_status: str = data.get("connection_status", "Unknown")
        self._device_type: str = data.get("device_type", "Wifi")
        self._manuf_model: str = data.get("manuf_model", "Unknown")
        self._version: Union[int, None] = None
        self._revision = None

        self._raw_properties: dict[str, dict[str, Any]] = {}
        self._properties: Properties = {}

    @property
    def api(self) -> OwletAPI:
        return self._api

    @property
    def version(self) -> Union[int, None]:
        return self._version

    @property
    def name(self) -> str:
        return self._name

    @property
    def model(self) -> str:
        return self._model

    @property
    def serial(self) -> str:
        return self._serial

    @property
    def oem_model(self) -> str:
        return self._oem_model

    @property
    def sw_version(self) -> str:
        return self._sw_version

    @property
    def mac(self) -> str:
        return self._mac

    @property
    def lan_ip(self) -> str:
        return self._lan_ip

    @property
    def connection_status(self) -> str:
        return self._connection_status

    @property
    def device_type(self) -> str:
        return self._device_type

    @property
    def manuf_model(self) -> str:
        return self._manuf_model

    @property
    def properties(self) -> Properties:
        return self._properties

    @property
    def raw_properties(self) -> dict[str, dict[str, Any]]:
        return self._raw_properties

    @property
    def revision(self) -> Optional[int]:
        return self._revision

    def get_property(self, property: PropertyKey) -> Union[bool, str, float, int, None]:
        """Returns the specific property based on the property argument passed in.

        Parameters
        ----------
        property (str):The required property

        Returns
        -------
        (str):Request property as a string

        """
        return self._properties[property]

    async def _normalise_properties(
        self,
    ) -> Properties:
        """Takes the raw properties dictionary returned from the API and formats it into another dict that is more stripped down and easier to work with.

        Parameters
        ----------
            raw_properties (dict[str:dict]):The raw properties returned from the API call

        Returns
        -------
            (dict):Returns the stripped down properties as a dict

        """
        properties: Properties = {}

        for data_type, properties_tmp in PROPERTIES.items():
            for key, property in properties_tmp.items():
                if property in self._raw_properties:
                    properties[key] = _convert(
                        data_type, self._raw_properties[property].get("value")
                    )

        try:
            properties["firmware_update_status"] = json.loads(
                self._raw_properties["FW_UPDATE_STATUS"]["value"]
            )["primary"].lower()
        except (KeyError, TypeError, ValueError, AttributeError):
            pass

        for key, raw_name in (
            ("base_firmware", "oem_base_version"),
            ("sock_firmware", "oem_sock_version"),
        ):
            try:
                app = json.loads(self._raw_properties[raw_name]["value"])["app"]
            except (KeyError, TypeError, ValueError):
                continue
            if isinstance(app, str):
                properties[key] = app

        if self._version == 3:
            try:
                vitals = json.loads(
                    self._raw_properties["REAL_TIME_VITALS"]["value"],
                )
            except (TypeError, ValueError):
                logger.warning("Unreadable REAL_TIME_VITALS for %s", self.serial)
                vitals = {}

            for data_type, vitals_list in VITALS_3.items():
                for vital_desc, vital_key in vitals_list.items():
                    if vital_key not in vitals:
                        continue
                    if vital_desc == "base_station_on":
                        properties[vital_desc] = vitals[vital_key]
                    else:
                        properties[vital_desc] = _convert(
                            data_type, vitals[vital_key]
                        )

            if (
                updated := _updated_at(self._raw_properties.get("REAL_TIME_VITALS"))
            ) is not None:
                properties["last_updated"] = updated

        if self._version == 2:
            for data_type, vitals_list in VITALS_2.items():
                for vital_desc, vital_key in vitals_list.items():
                    if vital_key in self._raw_properties:
                        properties[vital_desc] = _convert(
                            data_type, self._raw_properties[vital_key].get("value")
                        )

            # The v2 sock posts heart rate and oxygen as separate properties,
            # and Owlet only stores a new oxygen value when it changes. So the
            # sock is live if either one is updating.
            timestamps = [
                updated
                for key in ("HEART_RATE", "OXYGEN_LEVEL")
                if (updated := _updated_at(self._raw_properties.get(key)))
                is not None
            ]
            if timestamps:
                properties["last_updated"] = max(timestamps)

        return properties

    async def _check_version(self) -> None:
        version = 0
        if "REAL_TIME_VITALS" in self._raw_properties:
            version = 3
        elif "CHARGE_STATUS" in self._raw_properties:
            version = 2
        self._version = version

    async def _check_revision(self) -> None:
        # The revision is only shown in diagnostics, so a firmware that drops
        # or changes oem_sock_version must not fail every poll.
        try:
            revision_json = json.loads(
                self._raw_properties["oem_sock_version"]["value"],
            )
            self._revision = revision_json["rev"]
        except (KeyError, TypeError, ValueError):
            logger.debug("Unreadable oem_sock_version for %s", self.serial)

    async def update_properties(
        self,
    ) -> PropertiesDict:
        """Calls the Owlet api to update the properties and then returns the raw response dict, the formatted dict from
        normalise_properties and any new api tokens if they have changed.

        Returns
        -------
        (dict):Dictionary containing three dictionaries, one with the raw json response from the API and another with the stripped down
        properties from normalise_properties, the third will contain the new api tokens if they have changed, if they haven't changed this will be None

        """
        properties = await self._api.get_properties(self.serial)
        self._raw_properties = properties["response"]
        if self._version is None:
            await self._check_version()
        if self._revision is None and self._version == 3:
            await self._check_revision()
        self._properties = await self._normalise_properties()

        response: PropertiesDict = {
            "raw_properties": self._raw_properties,
            "properties": self._properties,
        }

        if "tokens" in properties:
            response["tokens"] = properties["tokens"]

        return response

    async def control_base_station(self, on: bool) -> bool:
        """Calls the Owlet api to turn the base station on or off, returns a bool if this was successful.

        Returns
        -------
        (bool):Was the command successful

        """
        value = json.dumps(
            {"ts": int(time.time()), "val": "true" if on else "false"},
        )
        data = {"datapoint": {"metadata": {}, "value": value}}

        response = await self._api.post_command(
            self.serial,
            "BASE_STATION_ON_CMD",
            data,
        )

        return True if response else False


def _updated_at(raw_property: Optional[dict[str, Any]]) -> Optional[datetime.datetime]:
    """Return when Ayla last stored a value for this property, in UTC."""
    try:
        return datetime.datetime.strptime(
            raw_property["data_updated_at"], "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=datetime.timezone.utc)
    except (KeyError, TypeError, ValueError):
        return None
