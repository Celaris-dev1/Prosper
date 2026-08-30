from .models import Score, HighScore
import datetime

def calculate_score(level_id, time_taken, coins_collected, player_id):
    # Simplified scoring for demonstration
    base_score = coins_collected * 100
    time_bonus = 10000 / (time_taken / 1000) if time_taken > 0 else 0
    score = base_score + time_bonus
    return Score(player_id, level_id, time_taken, coins_collected, score)

def update_high_scores(score):
    # Mock high score update for demonstration
    # In a real scenario, this would interact with a database
    high_score = HighScore(score.player_id, score.level_id, score.time_taken, score.coins_collected)
    high_score.rank = determine_rank(high_score)
    return high_score

def determine_rank(score):
    # Mock ranking system for demonstration
    # Would typically query a database for current high scores
    return 1  # Always rank 1 for this example