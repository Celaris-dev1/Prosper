from typing import List
from score_persistence.models import Score
from score_persistence import repository

class ScoreServiceError(Exception):
    """Custom exception for service-related errors."""
    pass

class ScoreService:
    """
    Manages game scores, including recording new scores and retrieving high scores.
    """

    def record_score(self, player_name: str, score_value: int) -> Score:
        """
        Records a new score for a player.
        Performs input validation before persisting the score.

        Args:
            player_name: The name of the player.
            score_value: The score achieved by the player.

        Returns:
            The created Score object.

        Raises:
            ScoreServiceError: If input validation fails or persistence encounters an issue.
        """
        if not isinstance(player_name, str) or not player_name.strip():
            raise ScoreServiceError("Player name cannot be empty.")
        if not isinstance(score_value, int) or score_value < 0:
            raise ScoreServiceError("Score must be a non-negative integer.")

        score = Score(player_name=player_name.strip(), score=score_value)
        try:
            repository.add_score_entry(score.to_dict())
        except repository.ScoreRepositoryError as e:
            raise ScoreServiceError(f"Failed to record score due to persistence error: {e}") from e
        return score

    def get_high_scores(self, limit: int = 10) -> List[Score]:
        """
        Retrieves a list of high scores, sorted in descending order.

        Args:
            limit: The maximum number of high scores to return. Defaults to 10.

        Returns:
            A list of Score objects, representing the top scores.

        Raises:
            ScoreServiceError: If retrieval encounters an issue.
        """
        if not isinstance(limit, int) or limit <= 0:
            raise ScoreServiceError("Limit must be a positive integer.")

        try:
            score_dicts = repository.get_all_score_entries()
        except repository.ScoreRepositoryError as e:
            raise ScoreServiceError(f"Failed to retrieve scores due to persistence error: {e}") from e

        scores = [Score.from_dict(d) for d in score_dicts]
        scores.sort(key=lambda s: s.score, reverse=True)
        return scores[:limit]