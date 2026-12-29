"""The sources, shared by every location set up, each fetched on its own cycle.

One hub lives in hass.data while any entry is loaded, so two locations never
download the same 1.7 MB file twice. A source that fails keeps its last result
and is tried again at the next refresh; the failure shows in adapters_status.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
import logging
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .adapters import AdapterResult, BaseAirspaceAdapter
from .adapters.ais_notam import AisNotamAdapter
from .adapters.traficom_uas import TraficomUasAdapter
from .const import DOMAIN, SOURCE_AIS, SOURCE_UAS, STORAGE_KEY, STORAGE_VERSION
from .models import AirspaceZone, NotamMessage

_LOGGER = logging.getLogger(__name__)

STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_STALE = "stale"  # Failed now; showing what was read before.
STATUS_DISABLED = "disabled"
STATUS_PENDING = "pending"

FETCH_ERRORS = (aiohttp.ClientError, TimeoutError, ValueError, UnicodeDecodeError)


@dataclass(slots=True)
class SourceState:
    adapter: BaseAirspaceAdapter
    fetched: datetime | None = None
    status: str = STATUS_PENDING
    error: str | None = None
    failures: int = 0
    users: set[str] = field(default_factory=set)


class SourceHub:
    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        session = async_get_clientsession(hass)
        home = (hass.config.latitude, hass.config.longitude)
        self.sources: dict[str, SourceState] = {
            SOURCE_AIS: SourceState(AisNotamAdapter(hass, session, home)),
            SOURCE_UAS: SourceState(TraficomUasAdapter(hass, session)),
        }
        self._lock = asyncio.Lock()
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self._loaded = False
        self._save_pending = False

    @classmethod
    def get(cls, hass: HomeAssistant) -> SourceHub:
        data = hass.data.setdefault(DOMAIN, {})
        if "hub" not in data:
            data["hub"] = cls(hass)
        return data["hub"]

    def attach(self, entry_id: str, sources: list[str]) -> None:
        for key, state in self.sources.items():
            if key in sources:
                state.users.add(entry_id)
            else:
                state.users.discard(entry_id)

    def detach(self, entry_id: str) -> bool:
        """Forget an entry. True when no entry uses the hub any more."""
        for state in self.sources.values():
            state.users.discard(entry_id)
        return not any(state.users for state in self.sources.values())

    async def _async_load(self) -> None:
        if self._loaded:
            return
        self._loaded = True
        stored = await self._store.async_load()
        if stored and SOURCE_AIS in stored:
            ais = self.sources[SOURCE_AIS].adapter
            assert isinstance(ais, AisNotamAdapter)
            try:
                await self.hass.async_add_executor_job(ais.load_dict, stored[SOURCE_AIS])
            except (KeyError, TypeError, ValueError) as err:
                _LOGGER.debug("Ignoring stored AIP areas: %s", err)

    def _stored(self) -> dict[str, Any]:
        ais = self.sources[SOURCE_AIS].adapter
        assert isinstance(ais, AisNotamAdapter)
        self._save_pending = False
        return {SOURCE_AIS: ais.as_dict()}

    async def async_refresh(self, now: datetime | None = None) -> None:
        """Fetch every source in use whose cycle has come round. Sources run side by side."""
        async with self._lock:
            await self._async_load()
            now = now or dt_util.utcnow()
            due = [
                state
                for state in self.sources.values()
                if state.users and (state.fetched is None or now - state.fetched >= state.adapter.interval)
            ]
            if not due:
                return
            await asyncio.gather(*(self._fetch(state, now) for state in due))
            if any(s is self.sources[SOURCE_AIS] and s.status == STATUS_OK for s in due):
                self._save_pending = True
                self._store.async_delay_save(self._stored, 30)

    async def async_flush(self) -> None:
        """Write a waiting save now, so that no old timer outlives the hub."""
        if self._save_pending:
            await self._store.async_save(self._stored())

    async def _fetch(self, state: SourceState, now: datetime) -> None:
        key = state.adapter.key
        try:
            await state.adapter.async_fetch()
        except FETCH_ERRORS as err:
            state.failures += 1
            state.error = str(err) or type(err).__name__
            state.status = STATUS_STALE if state.adapter.last else STATUS_ERROR
            # Try again at the next refresh, not a whole cycle later; warn once.
            state.fetched = None
            if state.failures == 1:
                _LOGGER.warning("Couldn't read %s: %s", key, state.error)
            else:
                _LOGGER.debug("Couldn't read %s (%s times): %s", key, state.failures, state.error)
            return
        if state.failures:
            _LOGGER.info("%s could be read again", key)
        state.fetched, state.status, state.error, state.failures = now, STATUS_OK, None, 0

    def results(self, sources: list[str]) -> tuple[list[AirspaceZone], list[NotamMessage]]:
        zones: list[AirspaceZone] = []
        notams: list[NotamMessage] = []
        for key in sources:
            last: AdapterResult | None = self.sources[key].adapter.last
            if last:
                zones.extend(last.zones)
                notams.extend(last.notams)
        return zones, notams

    def status(self, sources: list[str]) -> dict[str, str]:
        return {key: state.status if key in sources else STATUS_DISABLED for key, state in self.sources.items()}

    def any_data(self, sources: list[str]) -> bool:
        return any(self.sources[key].adapter.last is not None for key in sources)

    def diagnostics(self) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, state in self.sources.items():
            last = state.adapter.last
            out[key] = {
                "status": state.status,
                "error": state.error,
                "failures": state.failures,
                "fetched": state.fetched.isoformat() if state.fetched else None,
                "users": len(state.users),
                "zones": len(last.zones) if last else None,
                "notams": len(last.notams) if last else None,
                "skipped": len(last.skipped) if last else None,
                "skipped_examples": [s.split(":")[0] for s in (last.skipped[:10] if last else [])],
            }
        return out
