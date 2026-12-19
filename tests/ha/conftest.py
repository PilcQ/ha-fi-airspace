"""Fixtures for tests inside Home Assistant."""

from __future__ import annotations

from collections.abc import Generator
from datetime import UTC, datetime

import pytest

from custom_components.fi_airspace.adapters.ais.polling import BULLETIN_URL, ENR_5_1_URL
from custom_components.fi_airspace.adapters.traficom_uas import URL as UAS_URL

from ..conftest import FIXTURES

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
    yield aioclient_mock


@pytest.fixture
def at_time(freezer):
    freezer.move_to(NOW)
    return freezer
