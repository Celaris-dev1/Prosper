import pytest

from factions import FactionService, FactionRole, FactionError, FactionNotFoundError, FactionPermissionError, FactionMemberAlreadyInFactionError, FactionMemberNotInFactionError, FactionNameTooLongError, FactionTagTooLongError, FactionTagInvalidError


@pytest.fixture
def service():
    return FactionService()


@pytest.fixture
def faction(service):
    return service.create_faction("Test Guild", "TG", "A test faction", "user1")


def test_create_faction(service):
    f = service.create_faction("Alpha", "A", "First faction", "leader1")
    assert f.id
    assert f.name == "Alpha"
    assert f.tag == "A"
    assert f.leader_id == "leader1"
    assert f.is_leader("leader1")
    assert len(f.members) == 1


def test_create_faction_invalid_name(service):
    with pytest.raises(FactionNameTooLongError):
        service.create_faction("x" * 51, "A", "desc", "leader1")


def test_create_faction_invalid_tag(service):
    with pytest.raises(FactionTagTooLongError):
        service.create_faction("Alpha", "ABCDEF", "desc", "leader1")
    with pytest.raises(FactionTagInvalidError):
        service.create_faction("Alpha", "A!", "desc", "leader1")


def test_join_faction(service, faction):
    f = service.join_faction(faction.id, "user2")
    assert f.is_member("user2")
    assert f.get_member("user2").role == FactionRole.MEMBER


def test_join_faction_already_member(service, faction):
    with pytest.raises(FactionMemberAlreadyInFactionError):
        service.join_faction(faction.id, "user1")


def test_leave_faction(service, faction):
    service.join_faction(faction.id, "user2")
    service.leave_faction(faction.id, "user2")
    assert not faction.is_member("user2")


def test_leave_faction_leader_forbidden(service, faction):
    with pytest.raises(FactionPermissionError):
        service.leave_faction(faction.id, "user1")


def test_promote_member(service, faction):
    service.join_faction(faction.id, "user2")
    service.promote_member(faction.id, "user2", "user1")
    assert faction.get_member("user2").role == FactionRole.OFFICER


def test_promote_member_not_leader(service, faction):
    service.join_faction(faction.id, "user2")
    with pytest.raises(FactionPermissionError):
        service.promote_member(faction.id, "user2", "user2")


def test_demote_member(service, faction):
    service.join_faction(faction.id, "user2")
    service.promote_member(faction.id, "user2", "user1")
    service.demote_member(faction.id, "user2", "user1")
    assert faction.get_member("user2").role == FactionRole.MEMBER


def test_transfer_leadership(service, faction):
    service.join_faction(faction.id, "user2")
    service.transfer_leadership(faction.id, "user2", "user1")
    assert faction.is_leader("user2")
    assert faction.get_member("user1").role == FactionRole.OFFICER


def test_delete_faction(service, faction):
    service.delete_faction(faction.id, "user1")
    assert service.get_faction(faction.id) is None


def test_delete_faction_not_leader(service, faction):
    service.join_faction(faction.id, "user2")
    with pytest.raises(FactionPermissionError):
        service.delete_faction(faction.id, "user2")


def test_update_faction(service, faction):
    service.join_faction(faction.id, "user2")
    service.promote_member(faction.id, "user2", "user1")
    updated = service.update_faction(faction.id, "user2", name="New Name", description="New desc")
    assert updated.name == "New Name"
    assert updated.description == "New desc"


def test_update_faction_permission_denied(service, faction):
    service.join_faction(faction.id, "user2")
    with pytest.raises(FactionPermissionError):
        service.update_faction(faction.id, "user2", name="New Name")


def test_get_faction_not_found(service):
    with pytest.raises(FactionNotFoundError):
        service.get_faction("nonexistent")