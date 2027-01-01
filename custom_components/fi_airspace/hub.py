"""The sources, shared by every location set up, each fetched on its own cycle.

One hub lives in hass.data while any entry is loaded, so two locations never
download the same 1.7 MB file twice. A source that fails keeps its last result
and is tried again at the next refresh; the failure shows in adapters_status. A slow
source finishes in the background: locations go on with what was read before.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
import logging
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .adapters import AdapterResult, BaseAirspaceAdapter
from .adapters.ais_notam import AisNotamAdapter
from .adapters.traficom_uas import TraficomUasAdapter
from .const import DOMAIN, SOURCE_AIS, SOURCE_PATIENCE_S, SOURCE_UAS, STORAGE_KEY, STORAGE_VERSION
from .exceptions import error_text
from .models import AirspaceZone, NotamMessage

_LOGGER = logging.getLogger(__name__)

STATUS_OK = "ok"
STATUS_ERROR = "error"
STATUS_STALE = "stale"  # Failed now; showing what was read before.
STATUS_DISABLED = "disabled"
STATUS_PENDING = "pending"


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
        self._tasks: set[asyncio.Task[None]] = set()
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

    async def async_refresh(self, now: datetime | None = None, sources: list[str] | None = None) -> None:
        """Fetch every source in use whose cycle has come round.

        Waits for the end only until each of the given sources has been tried once. After
        that a slow source gets a short while, and its result is used when it arrives.
        """
        task = self.hass.async_create_background_task(self._refresh(now or dt_util.utcnow()), f"{DOMAIN} sources")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        tried = sources is not None and all(self.sources[key].status != STATUS_PENDING for key in sources)
        await asyncio.wait({task}, timeout=SOURCE_PATIENCE_S if tried else None)
        if task.done() and not task.cancelled():
            task.result()

    async def _refresh(self, now: datetime) -> None:
        """Sources run side by side, refreshes one after another."""
        failures = {key: state.failures for key, state in self.sources.items()}
        async with self._lock:
            await self._async_load()
            due = [
                state
                for state in self.sources.values()
                if state.users
                and (state.fetched is None or now - state.fetched >= state.adapter.interval)
                # It failed for another location while this one waited: not again at once.
                and state.failures <= failures[state.adapter.key]
            ]
            if not due:
                return
            await asyncio.gather(*(self._fetch(state, now) for state in due))
            if any(s is self.sources[SOURCE_AIS] and s.status == STATUS_OK for s in due):
                self._save_pending = True
                self._store.async_delay_save(self._stored, 30)

    async def async_flush(self) -> None:
        """Stop fetching and write a waiting save now, so that no old task or timer outlives the hub."""
        tasks = list(self._tasks)
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if self._save_pending:
            await self._store.async_save(self._stored())

    async def _fetch(self, state: SourceState, now: datetime) -> None:
        key = state.adapter.key
        try:
            await state.adapter.async_fetch()
        except Exception as err:  # a page in a new shape must not stop the other source
            state.failures += 1
            state.error = error_text(err)
            state.status = STATUS_STALE if state.adapter.last else STATUS_ERROR
            # The page may have been read but not understood: ask for it whole again, not for a 304.
            state.adapter.etag = state.adapter.last_modified = None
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
