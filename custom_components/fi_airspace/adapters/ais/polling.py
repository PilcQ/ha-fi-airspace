# Vendored from jesmak/finnish_airspace (https://github.com/jesmak/finnish_airspace), MIT licence,
# Copyright (c) 2026 Jesse Mäkinen. See LICENSES/finnish_airspace-MIT.txt.
# fi_airspace: the addresses and poll timing of const.py and coordinator.py, without Home Assistant.
"""Where ais.fi's pages are and when to read them."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from email.utils import parsedate_to_datetime

# The content of the IFR bulletin for the whole Helsinki FIR, in ISO-8859-1 by its own markup.
BULLETIN_URL = "https://www.ais.fi/bulletins/efinen.htm"
# In UTF-8 by its own markup.
ENR_5_1_URL = "https://www.ais.fi/eaip/currently_effective/eAIP/EF-ENR%205.1-en-GB.html"
# An AIRAC supplement has "A_" before its year.
SUPPLEMENT_URL = "https://www.ais.fi/aipsup/Sup/S{year}/EF_SUP_{airac}{year}_{number:03d}_en.pdf"

# The bulletin is updated every half hour, and the page says when next. Polled a little after that.
POLL = timedelta(minutes=30)
AFTER_UPDATE = timedelta(minutes=3)
# A page late to update, or one from a node of the CDN still behind, is fetched again after this.
LATE = timedelta(minutes=5)
ENR_5_1_POLL = timedelta(days=1)
# A supplement no NOTAM has named for this long is forgotten.
SUPPLEMENT_KEPT = timedelta(days=30)


def next_poll(fetched: datetime, next_update: time | None) -> datetime:
    """A little after the bulletin's next update. The page gives only a time of day, so it is the next such time after
    the fetch, unless that time passed within the last half hour: then the page is late to update, or came from a node
    of the CDN still behind, and the bulletin is polled again soon. A time further away than half an hour, or none,
    means polling again in half an hour.
    """
    if next_update is None:
        return fetched + POLL
    update = datetime.combine(fetched.date(), next_update, UTC)
    if update > fetched:
        update -= timedelta(days=1)
    if fetched - update < POLL:
        return fetched + LATE
    update += timedelta(days=1)
    return update + AFTER_UPDATE if update - fetched <= POLL else fetched + POLL


def last_modified(value: str | None) -> datetime | None:
    try:
        return parsedate_to_datetime(value) if value else None
    except ValueError:
        return None
