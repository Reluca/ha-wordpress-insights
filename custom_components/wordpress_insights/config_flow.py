"""Einrichtung, erneute Anmeldung und Neukonfiguration."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import (
    CONF_HOST,
    CONF_NAME,
    CONF_PASSWORD,
    CONF_PORT,
    CONF_SSL,
    CONF_USERNAME,
)
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DATABASE,
    CONF_PREFIX,
    CONF_TIME_ZONE,
    DEFAULT_NAME,
    DEFAULT_PORT,
    DEFAULT_PREFIX,
    DOMAIN,
    OPTIONAL_GROUPS,
)
from .coordinator import create_database
from .core.models import SiteInfo
from .core.provider import ProviderError
from .providers.wordpress import WordPressProvider
from .providers.wp_statistics import WPStatisticsProvider

_LOGGER = logging.getLogger(__name__)

PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


def _schema(defaults: Mapping[str, Any], *, with_name: bool) -> vol.Schema:
    def required(key: str, fallback: Any = None) -> vol.Required:
        value = defaults.get(key, fallback)
        if value is None:
            return vol.Required(key)
        return vol.Required(key, description={"suggested_value": value})

    def optional(key: str) -> vol.Optional:
        # Leer = aus WordPress übernehmen.
        return vol.Optional(
            key, description={"suggested_value": defaults.get(key)}, default=""
        )

    fields: dict[Any, Any] = {}
    if with_name:
        fields[optional(CONF_NAME)] = str
    fields.update(
        {
            required(CONF_HOST): str,
            required(CONF_PORT, DEFAULT_PORT): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=65535)
            ),
            required(CONF_DATABASE): str,
            required(CONF_USERNAME): str,
            vol.Required(CONF_PASSWORD): PASSWORD,
            vol.Optional(
                CONF_PREFIX,
                description={
                    "suggested_value": defaults.get(CONF_PREFIX, DEFAULT_PREFIX)
                },
                default="",
            ): str,
            optional(CONF_TIME_ZONE): str,
            vol.Required(CONF_SSL, default=defaults.get(CONF_SSL, False)): bool,
        }
    )
    return vol.Schema(fields)


def _unique_id(data: Mapping[str, Any]) -> str:
    return (
        f"{data[CONF_HOST]}:{data[CONF_PORT]}/{data[CONF_DATABASE]}/{data[CONF_PREFIX]}"
    ).lower()


class InsightsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Config Flow für WordPress Insights."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> InsightsOptionsFlow:
        return InsightsOptionsFlow()

    async def _site_info(self, data: Mapping[str, Any]) -> SiteInfo:
        """Titel und Zeitzone aus WordPress, sofern die Sicht dafür eingerichtet ist."""
        provider = WordPressProvider(create_database(data))
        try:
            return await self.hass.async_add_executor_job(provider.site_info)
        except ProviderError:
            return SiteInfo(None, None)

    async def _validate(self, data: dict[str, Any]) -> dict[str, str]:
        if data.get(CONF_TIME_ZONE) and (
            await dt_util.async_get_time_zone(data[CONF_TIME_ZONE]) is None
        ):
            return {CONF_TIME_ZONE: "invalid_time_zone"}
        try:
            provider = WPStatisticsProvider(create_database(data))
            await self.hass.async_add_executor_job(provider.check)
        except ProviderError as err:
            return {"base": err.reason}
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Unexpected error while checking the database")
            return {"base": "unknown"}
        return {}

    async def _complete_time_zone(
        self, data: dict[str, Any], info: SiteInfo | None = None
    ) -> None:
        if data.get(CONF_TIME_ZONE):
            return
        zone = (info or await self._site_info(data)).time_zone
        if not zone or await dt_util.async_get_time_zone(zone) is None:
            zone = self.hass.config.time_zone
        data[CONF_TIME_ZONE] = zone

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(user_input)
            name = data.pop(CONF_NAME, "").strip()
            await self.async_set_unique_id(_unique_id(data))
            self._abort_if_unique_id_configured()
            if not (errors := await self._validate(data)):
                info = await self._site_info(data)
                await self._complete_time_zone(data, info)
                return self.async_create_entry(
                    title=name or info.title or DEFAULT_NAME, data=data
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input or {}, with_name=True),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = dict(user_input)
            unique_id = _unique_id(data)
            if any(
                other.unique_id == unique_id and other.entry_id != entry.entry_id
                for other in self._async_current_entries()
            ):
                return self.async_abort(reason="already_configured")
            if not (errors := await self._validate(data)):
                await self._complete_time_zone(data)
                return self.async_update_reload_and_abort(
                    entry, unique_id=unique_id, data=data
                )
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_schema(user_input or entry.data, with_name=False),
            errors=errors,
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reauth_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            data = {**entry.data, **user_input}
            if not (errors := await self._validate(data)):
                return self.async_update_reload_and_abort(entry, data=data)
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_USERNAME, default=entry.data[CONF_USERNAME]): str,
                    vol.Required(CONF_PASSWORD): PASSWORD,
                }
            ),
            errors=errors,
        )


class InsightsOptionsFlow(OptionsFlowWithReload):
    """Zuschalten der Gruppen."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        group, default=self.config_entry.options.get(group, False)
                    ): bool
                    for group in OPTIONAL_GROUPS
                }
            ),
        )
