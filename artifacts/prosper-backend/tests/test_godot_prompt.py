"""The Godot integration prompt must match the game's dimension (it used to say Node3D for every game)."""
from pathlib import Path
from types import SimpleNamespace

from conductor import builder as B
from conductor.state import Store

DB = Path(__file__).resolve().parent.parent / "data" / "conductor" / "conductor" / "state.db"


def _prompt(units_text_3d: bool):
    from conductor.models import Unit, UnitKind
    from conductor.builder import ContractRegistry
    kinds = list(UnitKind)
    mk = lambda i, t, s: Unit(id=i, title=t, kind=kinds[0], summary=s, platform="godot+gdscript")
    units = [mk("player_controller", "Player",
                "3D first-person controller" if units_text_3d else "Side-view hopper"),
             mk("integration_pass", "Integration", "wires the units")]
    return B.build_prompt(units[1], ContractRegistry(), units)


def test_2d_game_gets_a_2d_contract_and_no_node3d_world():
    text = _prompt(False)
    assert "This is a 2D game" in text
    assert "The game world is a Node3D subtree" not in text
    assert "`:=`" in text and "never `load()`" in text        # the recurring GDScript pitfalls


def test_3d_game_still_gets_the_3d_contract():
    text = _prompt(True)
    assert "The game world is a Node3D subtree" in text
    assert "This is a 2D game" not in text
