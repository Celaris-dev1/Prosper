"""3D asset relevance: a space trader's "player ship" was a cassette player and its "star system" a boombox (Poly Haven keyword search)."""
from conductor.asset_fetcher import kit3d_fetcher as k, polyhaven_fetcher as ph

SPACE = ["models/craft_cargoA.glb", "models/craft_racer.glb", "models/craft_speederA.glb", "models/barrel.glb", "models/rocket_fuelA.glb",
         "models/meteor.glb", "models/desk_chair.glb", "models/monorail_trainCargo.glb"]


def test_player_ship_is_a_fast_craft_not_a_freighter():
    top = k.rank(["player ship"], SPACE)[0][1]
    assert top in ("craft_racer", "craft_speederA")


def test_cargo_crate_needs_the_head_noun_not_just_the_modifier():
    got = [s for _, s in k.rank(["cargo crate"], SPACE)]
    assert got == ["barrel"]                          # not craft_cargoA / monorail_trainCargo


def test_a_phrase_of_role_words_matches_nothing():
    assert k.rank(["star system"], SPACE) == [] and k.rank(["player"], SPACE) == []


def test_genre_picks_the_kits_first():
    assert k.kits_for("space_trader", ["player ship"])[:2] == ["space-kit", "space-station-kit"]
    assert k.kits_for("racing_3d", ["car"])[0] == "racing-kit"


def test_polyhaven_needs_a_specific_word_in_the_name(monkeypatch):
    monkeypatch.setattr(ph, "_catalogue", lambda: {
        "cassette_player": {"name": "Cassette Player", "tags": ["audio", "retro"], "categories": ["electronics"]},
        "boombox": {"name": "Boombox", "tags": ["audio", "sound system"], "categories": ["electronics"]},
        "dutch_ship_large_01": {"name": "Dutch Ship Large 01", "tags": ["ship", "boat"], "categories": ["vehicles"]}})
    assert ph.search(["player ship"]) == ["dutch_ship_large_01"]       # 'ship' is in the name; 'player' alone is no longer enough
    assert ph.search(["player"]) == [] and ph.search(["star system"]) == []
