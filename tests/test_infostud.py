"""Infostud prakse: selektori iz config/sources.yaml nad snimljenim karticama i straničenje."""

from datetime import UTC, date, datetime
from pathlib import Path
from types import SimpleNamespace

import yaml

from radar.normalize import to_opportunity
from radar.sources.html_generic import HtmlGenericSource

ROOT = Path(__file__).resolve().parent.parent
HTML = (ROOT / "tests" / "fixtures" / "infostud-prakse.html").read_text(encoding="utf-8")
NOW = datetime(2026, 12, 27, tzinfo=UTC)
CONFIG_ONLY = {"name", "type", "url", "fixture", "fixture_min"}


class FakeClient:
    def __init__(self, pages):
        self.pages, self.requested = pages, []

    def get(self, url):
        self.requested.append(url)
        return SimpleNamespace(text=self.pages[url])


def fetch(pages):
    cfg = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))
    entry = next(e for e in cfg["sources"] if e["name"] == "startuj-prakse")
    client = FakeClient({entry["url"]: pages[0], entry["url"] + "?page=2": pages[-1]})
    options = {k: v for k, v in entry.items() if k not in CONFIG_ONLY}
    return HtmlGenericSource(entry["name"], client, entry["url"], **options).fetch(NOW), client


def test_infostud_cards_give_org_location_deadline_and_stable_url():
    items, _ = fetch([HTML])
    first, second = (to_opportunity(i, NOW.date()) for i in items)
    assert first.title == "Praksa - CRM Commercial tim"
    assert first.org == "Hemofarm a.d."
    assert "Beograd" in items[0].meta["location"]
    assert first.deadline == date(2027, 1, 10)
    assert first.url == (
        "https://poslovi.infostud.com/posao/praksa-crm-commercial-tim/hemofarm-ad/771098"
    )
    assert second.org == "eKapija.com d.o.o."
    assert second.deadline == date(2026, 12, 27)


def test_infostud_follows_pagination():
    link = '<a href="https://poslovi.infostud.com/oglasi-za-posao-praksa?page=2">2</a>'
    items, client = fetch([HTML + link, HTML])
    assert len(items) == 4
    assert client.requested[1:] == ["https://poslovi.infostud.com/oglasi-za-posao-praksa?page=2"]
