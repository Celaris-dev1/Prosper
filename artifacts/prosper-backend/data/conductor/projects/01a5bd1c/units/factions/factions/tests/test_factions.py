"""Unit tests for the factions service."""
import pytest

from factions.models import FactionRole
from factions.service import FactionService


@pytest.fixture
def service():
    return FactionService()


def test_create_faction(service):
    faction = service.create_faction("Test Guild", "A test faction", leader_id="player1")
    assert faction.id
    assert faction.name == "Test Guild"
    assert faction.description == "A test faction"
    assert len(faction.members) == 1
    assert faction.members["player1"].role == FactionRole.LEADER


def test_create_faction_invalid_name(service):
    with pytest.raises(ValueError):
        service.create_faction("ab", leader_id="player1")  # too short
    with pytest.raises(ValueError):
        service.create_faction("Invalid@Name", leader_id="player1")  # invalid char


def test_create_faction_missing_leader(service):
    with pytest.raises(ValueError):
        service.create_faction("Guild", leader_id="")


def test_get_faction(service):
    faction = service.create_faction("Guild", leader_id="player1")
    fetched = service.get_faction(faction.id)
    assert fetched == faction


def test_get_faction_not_found(service):
    assert service.get_faction("nonexistent") is None


def test_update_faction(service):
    faction = service.create_faction("Old Name", leader_id="player1")
    updated = service.update_faction(faction.id, name="New Name", description="Updated desc")
    assert updated.name == "New Name"
    assert updated.description == "Updated desc"


def test_update_faction_invalid_name(service):
    faction = service.create_faction("Guild", leader_id="player1")
    with pytest.raises(ValueError):
        service.update_faction(faction.id, name="x")


def test_delete_faction(service):
    faction = service.create_faction("Guild", leader_id="player1")
    service.delete_faction(faction.id)
    assert service.get_faction(faction.id) is None


def test_delete_faction_not_found(service):
    with pytest.raises(KeyError):
        service.delete_faction("nonexistent")


def test_list_factions(service):
    service.create_faction("Guild1", leader_id="p1")
    service.create_faction("Guild2", leader_id="p2")
    assert len(service.list_factions()) == 2


def test_join_faction(service):
    faction = service.create_faction("Guild", leader_id="p1")
    service.join_faction(faction.id, "p2")
    assert "p2" in faction.members
    assert faction.members["p2"].role == FactionRole.MEMBER


def test_join_faction_already_member(service):
    faction = service.create_faction("Guild", leader_id="p1")
    with pytest.raises(ValueError):
        service.join_faction(faction.id, "p1")


def test_leave_faction(service):
    faction = service.create_faction("Guild", leader_id="p1")
    service.join_faction(faction.id, "p2")
    service.leave_faction(faction.id, "p2")
    assert "p2" not in faction.members


def test_leave_faction_not_member(service):
    faction = service.create_faction("Guild", leader_id="p1")
    with pytest.raises(ValueError):
        service.leave_faction(faction.id, "p2")


def test_get_members(service):
    faction = service.create_faction("Guild", leader_id="p1")
    service.join_faction(faction.id, "p2")
    members = service.get_members(faction.id)
    assert len(members) == 2


def test_promote_member(service):
    faction = service.create_faction("Guild", leader_id="p1")
    service.join_faction(faction.id, "p2")
    service.promote_member(faction.id, "p2", FactionRole.OFFICER)
    assert faction.members["p2"].role == FactionRole.OFFICER


def test_promote_member_invalid_role(service):
    faction = service.create_faction("Guild", leader_id="p1")
    with pytest.raises(ValueError):
        service.promote_member(faction.id, "p1", "invalid_role")