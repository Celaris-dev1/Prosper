from conductor import build_skills as bs


def test_family_key_separates_3d_from_2d():
    assert bs.family_key("godot", "shooter", "3D arena shooter") == "3d:arena_3d"
    assert bs.family_key("threejs", "arena_3d") == "3d:arena_3d"
    assert bs.family_key("godot", "puzzle", "match 3") == "3d:unknown_3d"
    assert bs.family_key("phaser", "shooter") == "top_down_action"      # 2D is unchanged


def test_3d_request_finds_the_3d_seed_and_never_a_2d_one():
    for plat in ("godot", "threejs"):
        s = bs.find_build_skill(plat, "arena_3d", "small")
        assert s is not None and s.platform == plat and s.genre == "arena_3d"
    assert bs.find_build_skill("phaser", "arena_3d", "small") is None or bs.find_build_skill("phaser", "arena_3d", "small").platform == "phaser"


def test_seed_client_copies_match_the_generated_clients():
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    gen = root / "scaffolds" / "celaris" / "clients"
    seeds = root / "conductor" / "skill_seeds"
    for f in ("api.gd", "realtime.gd"):
        assert (seeds / "godot__arena_3d__small/units/net_client/scripts" / f).read_text() == (gen / "godot" / f).read_text(), f
    assert (seeds / "threejs__arena_3d__small/units/net_client/api.js").read_text() == (gen / "js" / "api.js").read_text()
