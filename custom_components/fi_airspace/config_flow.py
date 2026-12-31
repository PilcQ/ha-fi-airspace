"""Config flow: a location (Home Assistant's home or a point on the map), radius, zone types, heights and sources."""

from __future__ import annotations

import logging
from typing import Any

import aiohttp
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_LATITUDE, CONF_LOCATION, CONF_LONGITUDE, CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    LocationSelector,
    LocationSelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import voluptuous as vol

from .adapters.laji import check_token
from .const import (
    AIRCRAFT_RECEIVER,
    AIRCRAFT_SOURCE_OPTIONS,
    ALTITUDE_BANDS,
    CONF_AIRCRAFT_SOURCE,
    CONF_ALTITUDE_BAND,
    CONF_BIRD_DAYS,
    CONF_BIRDS,
    CONF_DRONE_FLIGHTS,
    CONF_LAJI_TOKEN,
    CONF_RADIUS,
    CONF_RECEIVER_URL,
    CONF_SOURCES,
    CONF_ZONE_TYPES,
    DEFAULT_AIRCRAFT_SOURCE,
    DEFAULT_ALTITUDE_BAND,
    DEFAULT_BIRD_DAYS,
    DEFAULT_RADIUS_KM,
    DEFAULT_ZONE_TYPES,
    DOMAIN,
    MAX_BIRD_DAYS,
    MAX_RADIUS_KM,
    MIN_BIRD_DAYS,
    MIN_RADIUS_KM,
    SOURCE_OPTIONS,
    ZONE_TYPE_OPTIONS,
)
from .coordinator import FiAirspaceConfigEntry

_LOGGER = logging.getLogger(__name__)

# Finland with a margin: the sources cover the Helsinki FIR only.
LAT_RANGE = (59.0, 70.5)
LON_RANGE = (19.0, 32.0)


def _schema(defaults: dict[str, Any], *, with_name: bool) -> vol.Schema:
    fields: dict[Any, Any] = {}
    if with_name:
        fields[vol.Required(CONF_NAME, default=defaults[CONF_NAME])] = TextSelector()
    fields.update(
        {
            vol.Required(
                CONF_LOCATION,
                default={
                    CONF_LATITUDE: defaults[CONF_LATITUDE],
                    CONF_LONGITUDE: defaults[CONF_LONGITUDE],
                    CONF_RADIUS: defaults[CONF_RADIUS] * 1000,
                },
            ): LocationSelector(LocationSelectorConfig(radius=True, icon="mdi:airplane-alert")),
            vol.Required(CONF_ZONE_TYPES, default=defaults[CONF_ZONE_TYPES]): SelectSelector(
                SelectSelectorConfig(
                    options=ZONE_TYPE_OPTIONS,
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                    translation_key=CONF_ZONE_TYPES,
                )
            ),
            vol.Required(CONF_ALTITUDE_BAND, default=defaults[CONF_ALTITUDE_BAND]): SelectSelector(
                SelectSelectorConfig(
                    options=list(ALTITUDE_BANDS),
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key=CONF_ALTITUDE_BAND,
                )
            ),
            vol.Required(CONF_SOURCES, default=defaults[CONF_SOURCES]): SelectSelector(
                SelectSelectorConfig(
                    options=SOURCE_OPTIONS,
                    multiple=True,
                    mode=SelectSelectorMode.LIST,
                    translation_key=CONF_SOURCES,
                )
            ),
            vol.Required(CONF_AIRCRAFT_SOURCE, default=defaults[CONF_AIRCRAFT_SOURCE]): SelectSelector(
                SelectSelectorConfig(
                    options=AIRCRAFT_SOURCE_OPTIONS,
                    mode=SelectSelectorMode.DROPDOWN,
                    translation_key=CONF_AIRCRAFT_SOURCE,
                )
            ),
            vol.Optional(
                CONF_RECEIVER_URL, description={"suggested_value": defaults.get(CONF_RECEIVER_URL) or None}
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.URL)),
            vol.Required(CONF_DRONE_FLIGHTS, default=defaults[CONF_DRONE_FLIGHTS]): BooleanSelector(),
            vol.Required(CONF_BIRDS, default=defaults[CONF_BIRDS]): BooleanSelector(),
            vol.Optional(
                CONF_LAJI_TOKEN, description={"suggested_value": defaults.get(CONF_LAJI_TOKEN) or None}
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            vol.Required(CONF_BIRD_DAYS, default=defaults[CONF_BIRD_DAYS]): NumberSelector(
                NumberSelectorConfig(
                    min=MIN_BIRD_DAYS, max=MAX_BIRD_DAYS, step=1, mode=NumberSelectorMode.BOX, unit_of_measurement="d"
                )
            ),
        }
    )
    return vol.Schema(fields)


def _options(user_input: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """Validate the form; return (options, errors)."""
    errors: dict[str, str] = {}
    loc = user_input[CONF_LOCATION]
    lat, lon = float(loc[CONF_LATITUDE]), float(loc[CONF_LONGITUDE])
    radius_m = loc.get(CONF_RADIUS)
    radius_km = round(float(DEFAULT_RADIUS_KM * 1000 if radius_m is None else radius_m) / 1000, 1)
    if not (LAT_RANGE[0] <= lat <= LAT_RANGE[1] and LON_RANGE[0] <= lon <= LON_RANGE[1]):
        errors[CONF_LOCATION] = "outside_finland"
    elif not MIN_RADIUS_KM <= radius_km <= MAX_RADIUS_KM:
        errors[CONF_LOCATION] = "invalid_radius"
    if not user_input.get(CONF_ZONE_TYPES):
        errors[CONF_ZONE_TYPES] = "no_zone_types"
    if not user_input.get(CONF_SOURCES):
        errors[CONF_SOURCES] = "no_sources"
    aircraft = user_input.get(CONF_AIRCRAFT_SOURCE, DEFAULT_AIRCRAFT_SOURCE)
    receiver = str(user_input.get(CONF_RECEIVER_URL) or "").strip()
    if aircraft == AIRCRAFT_RECEIVER and not receiver.lower().startswith(("http://", "https://")):
        errors[CONF_RECEIVER_URL] = "invalid_receiver_url"
    birds = bool(user_input.get(CONF_BIRDS, False))
    token = str(user_input.get(CONF_LAJI_TOKEN) or "").strip()
    if birds and not token:
        errors[CONF_LAJI_TOKEN] = "token_required"
    return (
        {
            CONF_LATITUDE: round(lat, 5),
            CONF_LONGITUDE: round(lon, 5),
            CONF_RADIUS: radius_km,
            CONF_ZONE_TYPES: list(user_input.get(CONF_ZONE_TYPES, [])),
            CONF_ALTITUDE_BAND: user_input.get(CONF_ALTITUDE_BAND, DEFAULT_ALTITUDE_BAND),
            CONF_SOURCES: list(user_input.get(CONF_SOURCES, [])),
            CONF_AIRCRAFT_SOURCE: aircraft,
            CONF_RECEIVER_URL: receiver,
            CONF_DRONE_FLIGHTS: bool(user_input.get(CONF_DRONE_FLIGHTS, False)),
            CONF_BIRDS: birds,
            CONF_LAJI_TOKEN: token,
            CONF_BIRD_DAYS: int(user_input.get(CONF_BIRD_DAYS, DEFAULT_BIRD_DAYS)),
        },
        errors,
    )


def _defaults(hass: HomeAssistant) -> dict[str, Any]:
    return {
        CONF_NAME: hass.config.location_name or "Koti",
        CONF_LATITUDE: hass.config.latitude,
        CONF_LONGITUDE: hass.config.longitude,
        CONF_RADIUS: DEFAULT_RADIUS_KM,
        CONF_ZONE_TYPES: list(DEFAULT_ZONE_TYPES),
        CONF_ALTITUDE_BAND: DEFAULT_ALTITUDE_BAND,
        CONF_SOURCES: list(SOURCE_OPTIONS),
        CONF_AIRCRAFT_SOURCE: DEFAULT_AIRCRAFT_SOURCE,
        CONF_RECEIVER_URL: "",
        CONF_DRONE_FLIGHTS: False,
        CONF_BIRDS: False,
        CONF_LAJI_TOKEN: "",
        CONF_BIRD_DAYS: DEFAULT_BIRD_DAYS,
    }


async def _check_birds(hass: HomeAssistant, options: dict[str, Any], errors: dict[str, str]) -> None:
    """Ask laji.fi whether the token works, when birds are on and the form is otherwise valid."""
    if errors or not options[CONF_BIRDS]:
        return
    try:
        if not await check_token(async_get_clientsession(hass), options[CONF_LAJI_TOKEN]):
            errors[CONF_LAJI_TOKEN] = "invalid_token"
    except (aiohttp.ClientError, TimeoutError) as err:
        _LOGGER.debug("laji.fi token check failed: %s", type(err).__name__)
        errors[CONF_LAJI_TOKEN] = "cannot_connect"


def _unique_id(options: dict[str, Any]) -> str:
    """One entry per place."""
    return f"{options[CONF_LATITUDE]:.3f},{options[CONF_LONGITUDE]:.3f}"


# Kept out of the translations: hassfest refuses URLs in strings.
PLACEHOLDERS = {"laji_url": "https://api.laji.fi/openapi"}


class FiAirspaceConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up one location."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        first = not self._async_current_entries()
        defaults = _defaults(self.hass)
        defaults[CONF_NAME] = (self.hass.config.location_name or "Koti") if first else "Mökki"
        if user_input is not None:
            options, errors = _options(user_input)
            await _check_birds(self.hass, options, errors)
            if not errors:
                await self.async_set_unique_id(_unique_id(options))
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=str(user_input[CONF_NAME]).strip() or defaults[CONF_NAME], data={}, options=options
                )
            defaults.update(options, **{CONF_NAME: user_input[CONF_NAME]})
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(defaults, with_name=True),
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Rename or move a location. Entities keep their ids and history: their unique ids use the entry id."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        defaults = _defaults(self.hass) | {**entry.options, CONF_NAME: entry.title}
        if user_input is not None:
            options, errors = _options(user_input)
            await _check_birds(self.hass, options, errors)
            if not errors:
                unique_id = _unique_id(options)
                if unique_id != entry.unique_id and any(
                    e.unique_id == unique_id for e in self._async_current_entries() if e.entry_id != entry.entry_id
                ):
                    return self.async_abort(reason="already_configured")
                self.hass.config_entries.async_update_entry(
                    entry, title=str(user_input[CONF_NAME]).strip() or entry.title, unique_id=unique_id, options=options
                )
                # A loaded entry reloads through its update listener.
                if not entry.update_listeners:
                    self.hass.config_entries.async_schedule_reload(entry.entry_id)
                return self.async_abort(reason="reconfigure_successful")
            defaults.update(options, **{CONF_NAME: user_input[CONF_NAME]})
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_schema(defaults, with_name=True),
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: FiAirspaceConfigEntry) -> OptionsFlow:
        return FiAirspaceOptionsFlow()


class FiAirspaceOptionsFlow(OptionsFlow):
    """Change the location, radius, zone types, heights and sources."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        defaults = _defaults(self.hass) | dict(self.config_entry.options)
        if user_input is not None:
            options, errors = _options(user_input)
            await _check_birds(self.hass, options, errors)
            entry = self.config_entry
            unique_id = _unique_id(options)
            if not errors and any(
                other.unique_id == unique_id
                for other in self.hass.config_entries.async_entries(DOMAIN)
                if other.entry_id != entry.entry_id
            ):
                errors[CONF_LOCATION] = "already_configured"
            if not errors:
                # One update, so the entry reloads once with the new unique id and options together.
                self.hass.config_entries.async_update_entry(entry, unique_id=unique_id, options=options)
                return self.async_create_entry(data=options)
            defaults.update(options)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(defaults, with_name=False),
            errors=errors,
            description_placeholders=PLACEHOLDERS,
        )
