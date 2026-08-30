def calculate_elo_change(player_elo: int, opponent_elo: int, score: float, k_factor: int = 32) -> int:
    """
    Calculate ELO change for a player.
    score: 1.0 for win, 0.0 for loss, 0.5 for draw.
    """
    expected = 1 / (1 + 10 ** ((opponent_elo - player_elo) / 400))
    return round(k_factor * (score - expected))

def update_elo(winner_elo: int, loser_elo: int) -> tuple[int, int]:
    """
    Update ELO after a match. Returns (new_winner_elo, new_loser_elo).
    """
    change = calculate_elo_change(winner_elo, loser_elo, 1.0)
    return winner_elo + change, loser_elo - change

def update_elo_team(team1_elos: list[int], team2_elos: list[int], winner_team: int) -> dict[str, int]:
    """
    Update ELO for all players in a match.
    team1_elos and team2_elos are lists of (player_id, elo) tuples.
    Returns dict mapping player_id -> new_elo.
    """
    # Simple approach: each player on winning team gains points based on average opponent ELO.
    # For simplicity, we pair players by index and update.
    # In a real system, you'd use a more sophisticated team ELO algorithm.
    new_elos = {}
    if winner_team == 1:
        winners = team1_elos
        losers = team2_elos
    else:
        winners = team2_elos
        losers = team1_elos

    # Pair winners and losers by index (if unequal, use average)
    for i, (w_id, w_elo) in enumerate(winners):
        if i < len(losers):
            l_elo = losers[i][1]
        else:
            l_elo = sum(e for _, e in losers) / len(losers) if losers else 1000
        new_w_elo, new_l_elo = update_elo(w_elo, l_elo)
        new_elos[w_id] = new_w_elo
        # We'll update losers later, but we need to avoid double counting.
        # For simplicity, we'll update losers separately.
    for i, (l_id, l_elo) in enumerate(losers):
        if i < len(winners):
            w_elo = winners[i][1]
        else:
            w_elo = sum(e for _, e in winners) / len(winners) if winners else 1000
        # We already updated winner, but we need to compute loser change.
        # Use the same function but with reversed roles.
        change = calculate_elo_change(l_elo, w_elo, 0.0)
        new_elos[l_id] = l_elo + change
    return new_elos