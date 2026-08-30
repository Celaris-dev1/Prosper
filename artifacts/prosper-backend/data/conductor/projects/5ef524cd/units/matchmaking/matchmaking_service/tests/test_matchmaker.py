import pytest
import fakeredis
from matchmaking_service.matchmaker import Matchmaker
from matchmaking_service.config import settings

@pytest.fixture
def redis_client():
    return fakeredis.FakeRedis(decode_responses=True)

@pytest.fixture
def matchmaker(redis_client):
    return Matchmaker(redis_client)

def test_join_and_leave_queue(matchmaker):
    matchmaker.join_queue("player1", "us-east", 1200)
    status = matchmaker.get_queue_status("player1")
    assert status["in_queue"] is True
    assert status["region"] == "us-east"
    assert status["elo"] == 1200

    matchmaker.leave_queue("player1")
    status = matchmaker.get_queue_status("player1")
    assert status["in_queue"] is False

def test_find_match_same_region(matchmaker):
    matchmaker.join_queue("p1", "eu", 1000)
    matchmaker.join_queue("p2", "eu", 1050)
    matches = matchmaker.find_matches()
    assert len(matches) == 1
    assert set(matches[0]["players"]) == {"p1", "p2"}
    assert matches[0]["region"] == "eu"

def test_find_match_different_regions(matchmaker):
    matchmaker.join_queue("p1", "eu", 1000)
    matchmaker.join_queue("p2", "us", 1000)
    matches = matchmaker.find_matches()
    assert len(matches) == 0

def test_find_match_elo_tolerance(matchmaker):
    matchmaker.join_queue("p1", "eu", 1000)
    matchmaker.join_queue("p2", "eu", 1200)  # diff > tolerance
    matches = matchmaker.find_matches()
    assert len(matches) == 0

def test_update_elo(matchmaker):
    matchmaker.join_queue("p1", "eu", 1000)
    matchmaker.join_queue("p2", "eu", 1000)
    # Simulate p1 wins
    new_elo1, new_elo2 = matchmaker.update_elo("p1", "p2", 1.0)
    assert new_elo1 > 1000
    assert new_elo2 < 1000
    # Check stored values
    assert int(matchmaker.redis.hget("player:p1", "elo")) == new_elo1
    assert int(matchmaker.redis.hget("player:p2", "elo")) == new_elo2