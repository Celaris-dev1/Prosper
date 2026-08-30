class ServerValidator:
    """
    Server-side validation interface for combat actions.
    In production, this would communicate with a backend service to verify
    player state, weapon ownership, and prevent cheating.
    """

    def validate_fire_request(
        self,
        player_id: str,
        weapon_id: str,
        position: tuple[float, float],
        target_position: tuple[float, float],
    ) -> bool:
        """
        Validates that a player is allowed to fire a specific weapon.

        Args:
            player_id: ID of the player.
            weapon_id: Weapon identifier.
            position: Player's current position.
            target_position: Aimed target position.

        Returns:
            True if the action is valid, False otherwise.
        """
        # Example checks: player exists, weapon is owned, position is within bounds.
        # For now, we accept all valid inputs (demo).
        return True

    def validate_damage(
        self, attacker_id: str, damage: float, target_id: str
    ) -> bool:
        """
        Validates that a damage application is legitimate.

        Args:
            attacker_id: ID of the attacking player.
            damage: Amount of damage.
            target_id: ID of the target.

        Returns:
            True if the damage is valid, False otherwise.
        """
        # Example: check damage is within allowed range, target is valid.
        return True