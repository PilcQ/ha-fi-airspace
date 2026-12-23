"""Fixtures for tests inside Home Assistant."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime
import re

import pytest

from custom_components.fi_airspace.adapters import adsb, laji
from custom_components.fi_airspace.adapters.ais.polling import BULLETIN_URL, ENR_5_1_URL
from custom_components.fi_airspace.adapters.traficom_uas import URL as UAS_URL

from ..conftest import FIXTURES

# Helsinki-Vantaa: the real FIN145 climbs out 8 km away and the test helicopter flies 4 km away.
EFHK = (60.3179, 24.9496)
ADSBFI = re.compile(r"https://opendata\.adsb\.fi/api/v3/lat/.*")
STANDING = FIXTURES / "standing_data"
LAJI_UNITS = re.compile(re.escape(laji.UNITS_URL) + ".*")
LAJI_USER = re.compile(re.escape(laji.USER_URL) + ".*")


@pytest.fixture(autouse=True)
def no_adsb_spacing(monkeypatch):
    """The limiter that spaces the requests would sleep on a frozen clock."""
    monkeypatch.setattr(adsb, "ADSBFI_SPACING_S", 0)


# Inside the new restricted circle EFR1916 of the real bulletin, while it is in force (24.12. 07-14 UTC).
TURKU_AREA = (60.4505, 22.2758)
# Inside the prohibited UAS zone FIN306 (Helsinki prison).
HELSINKI_PRISON = (60.1940, 24.9690)
NOW = datetime(2026, 12, 24, 8, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    return


@pytest.fixture
def sources(aioclient_mock) -> Generator:
    """Both sources answering from the saved responses; ENR 5.1 is down."""
    aioclient_mock.get(UAS_URL, text=(FIXTURES / "uas_reservations.json").read_text(encoding="utf-8"))
    aioclient_mock.get(
        BULLETIN_URL,
        content=(FIXTURES / "efinen.htm").read_bytes(),
        headers={"ETag": '"abc"', "Last-Modified": "Sat, 19 Dec 2026 20:01:33 GMT"},
    )
    aioclient_mock.get(ENR_5_1_URL, status=503)
    aioclient_mock.get(ADSBFI, content=(FIXTURES / "adsbfi_v3.json").read_bytes())
    base = adsb.STANDING_DATA
    aioclient_mock.get(f"{base}/routes/schema-01/F/FIN-all.csv", text=(STANDING / "FIN-all.csv").read_text("utf-8"))
    for prefix in ("EF", "VT", "YM"):
        aioclient_mock.get(
            f"{base}/airports/schema-01/{prefix[0]}/{prefix}.csv", text=(STANDING / f"{prefix}.csv").read_text("utf-8")
        )
    aioclient_mock.get(re.compile(re.escape(base) + ".*"), status=404)
    aioclient_mock.get(LAJI_UNITS, content=(FIXTURES / "laji_birds.json").read_bytes())
    aioclient_mock.get(LAJI_USER, json={"email": "x"})
    yield aioclient_mock


@pytest.fixture
def at_time(freezer):
    freezer.move_to(NOW)
    return freezer
