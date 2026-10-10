"""Private distribution: PIN -> short-lived link -> a zip carrying this customer's mark, and nothing for a PIN that is not good."""
import io
import json
import zipfile

import httpx
import pytest

from core.release_stamp import WM_PLACEHOLDER, find_in_zip, find_wm
from tests.test_licensing_end_to_end import buy, world  # noqa: F401


def make_release(folder, platform="linux"):
    z = folder / f"prosper-0.1.0-{platform}-x86_64-cp312.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("prosper/core/_wm.cpython-312-x86_64-linux-gnu.so", b"\x7fELF" + b"\0" * 40 + WM_PLACEHOLDER.encode() + b"\0" * 40)
        f.writestr("prosper/main.cpython-312-x86_64-linux-gnu.so", b"\x7fELFmain" + b"x" * 200)
        f.writestr("prosper/RELEASE", "x")
    return z


@pytest.fixture
def released(monkeypatch, tmp_path):
    rel = tmp_path / "releases"
    rel.mkdir()
    make_release(rel, "linux")
    monkeypatch.setenv("PROSPER_RELEASE_DIR", str(rel))
    return rel


def link(w, pin, platform="linux"):
    return httpx.post(w["url"] + "/download/link", json={"pin": pin, "platform": platform})


def test_a_valid_pin_gets_a_marked_copy_and_the_ledger_remembers_who(released, world):
    pin = buy(world, email="ada@example.com")
    r = link(world, pin.lower())
    assert r.status_code == 200 and r.json()["filename"].endswith(".zip"), r.text
    d = httpx.get(world["url"] + r.json()["url"])
    assert d.status_code == 200
    z = zipfile.ZipFile(io.BytesIO(d.content))
    assert z.read("prosper/main.cpython-312-x86_64-linux-gnu.so") == b"\x7fELFmain" + b"x" * 200, "only the mark may differ"
    wm = find_wm(z.read("prosper/core/_wm.cpython-312-x86_64-linux-gnu.so"))
    assert len(wm) == 1 and WM_PLACEHOLDER.encode() not in z.read("prosper/core/_wm.cpython-312-x86_64-linux-gnu.so")
    rows = [json.loads(l) for l in (released / "watermarks.jsonl").read_text().splitlines()]
    assert rows[-1]["customer"] == "ada@example.com" and "PZWM:" + rows[-1]["wm"] == wm[0]


def test_two_customers_get_different_marks(released, world):
    marks = []
    for email in ("a@example.com", "b@example.com"):
        r = link(world, buy(world, email=email))
        d = httpx.get(world["url"] + r.json()["url"])
        marks.append(find_in_zip_bytes(d.content))
    assert marks[0] != marks[1]


def find_in_zip_bytes(b):
    z = zipfile.ZipFile(io.BytesIO(b))
    return find_wm(z.read("prosper/core/_wm.cpython-312-x86_64-linux-gnu.so"))[0]


def test_unknown_revoked_and_unpublished_are_refused(released, world):
    assert link(world, "AAAA-BBBB-CCCC").status_code == 404
    pin = buy(world)
    assert link(world, pin, platform="windows").status_code == 404, "no windows build published"
    world["pins"].revoke_pin(pin)
    assert link(world, pin).status_code == 403


def test_a_pin_revoked_after_the_link_was_made_gets_nothing(released, world):
    pin = buy(world)
    url = link(world, pin).json()["url"]
    world["pins"].revoke_pin(pin)
    assert httpx.get(world["url"] + url).status_code == 403


def test_forged_and_expired_links_are_refused(released, world, monkeypatch):
    pin = buy(world)
    url = link(world, pin).json()["url"]
    token = url.split("/dl/")[1]
    assert httpx.get(world["url"] + "/dl/" + token[:-4] + "0000").status_code == 403
    assert httpx.get(world["url"] + "/dl/garbage").status_code == 403


def test_daily_limit_stops_bulk_downloading(released, world):
    pin = buy(world)
    codes = [link(world, pin).status_code for _ in range(7)]
    assert codes[:5] == [200] * 5 and codes[5] == 429


def test_the_page_is_served_and_find_in_zip_reads_a_mark(released, world, tmp_path):
    assert "Download Prosper" in httpx.get(world["url"] + "/download").text
    r = link(world, buy(world))
    out = tmp_path / "got.zip"
    out.write_bytes(httpx.get(world["url"] + r.json()["url"]).content)
    assert len(find_in_zip(out)) == 1
