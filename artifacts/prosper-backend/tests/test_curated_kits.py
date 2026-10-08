"""Curated asset kits and design-hint typing (offline: the pack zip is faked)."""
import io
import zipfile

from conductor.asset_fetcher import asset_router, curated_kits


HINTS = [
    {"name": "player_sprite", "prompt": "pixel art runner, 32x32, 4-frame run cycle and 1 jump pose"},
    {"name": "enemy_patroller", "prompt": "angry walking blob creature"},
    {"name": "coin_collectible", "prompt": "pixel art spinning gold coin, 16x16"},
    {"name": "spike_hazard", "prompt": "row of metal spikes"},
    {"name": "platform_tile", "prompt": "grass-topped dirt platform tile"},
    {"name": "background_layer", "prompt": "parallax sky with clouds"},
    {"name": "boss_portrait", "prompt": "a dragon"},
]


def _fake_pack():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for _, (_, files) in curated_kits.KITS["platformer"]["roles"].items():
            for _, member, _, _ in files:
                z.writestr(member, b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + (64).to_bytes(4, "big") * 2)
        z.writestr("License.txt", "CC0")
    return buf.getvalue()


def test_visual_hints_are_not_sfx():
    types = {h["name"]: asset_router._hint_asset_type(h) for h in HINTS}
    assert types["player_sprite"] == "sprite"      # prompt says "jump"
    assert types["coin_collectible"] == "sprite"   # prompt says "coin"
    assert asset_router._hint_asset_type({"name": "coin_sfx", "prompt": ""}) == "sfx"
    assert asset_router._hint_asset_type({"name": "menu_music", "prompt": ""}) == "music"


def test_platformer_kit_maps_roles_and_leaves_unplaced(tmp_path, monkeypatch):
    curated_kits._pack_zip.cache_clear()
    monkeypatch.setattr(curated_kits, "_pack_zip", lambda slug: _fake_pack())
    out = curated_kits.fetch_kit_assets("platformer", "phaser+js", HINTS, tmp_path)
    ids = {e["entity_id"] for e in out["sourced"]}
    assert {"player_idle", "player_walk_a", "enemy_walk_a", "coin", "spikes",
            "ground_top", "background", "sfx_jump", "sfx_coin"} <= ids
    assert all((tmp_path / e["entity_id"]).is_dir() for e in out["sourced"])
    assert all(e["meta_license"] == "CC0" for e in out["sourced"])
    assert [h["name"] for h in out["unplaced_hints"]] == ["boss_portrait"]
    assert (tmp_path / "LICENSE-new-platformer-pack.txt").exists()


def test_no_kit_for_other_genres_or_3d():
    assert curated_kits.kit_for("shooter", "phaser+js") is not None     # a space-shooter kit exists now
    assert curated_kits.kit_for("visual_novel", "phaser+js") is None
    assert curated_kits.kit_for("platformer", "godot+gdscript") is None
    assert curated_kits.kit_for("platformer", "phaser+js") is not None


def test_threejs_platform_gets_no_2d_kit():
    # "threejs" contains "js"; it used to match the 2D browser platforms and hand a 3D racer flat PNG car sprites
    assert curated_kits.kit_for("racing", "threejs") is None
    assert curated_kits.kit_for("racing", "three.js") is None
    assert curated_kits.kit_for("racing", "phaser") is not None
