"""Resource harvesting service."""

import random
from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from .models import ResourceType, HarvestResult


class HarvestingService:
    """Handles resource extraction from asteroids, planets, etc."""

    def __init__(self, session: Session):
        self.session = session

    def harvest(
        self,
        player_id: int,
        resource_type: ResourceType,
        amount: int,
    ) -> HarvestResult:
        """Simulate a harvesting action.

        In a full implementation, this would check player equipment, location,
        and yield modifiers. Here we simply validate and return the requested
        amount (subject to a random efficiency factor).
        """
        if amount <= 0:
            raise ValueError("Harvest amount must be positive")

        # Simulate yield efficiency (e.g., 80-120% of requested)
        efficiency = random.uniform(0.8, 1.2)
        actual_amount = int(amount * efficiency)
        if actual_amount < 1:
            actual_amount = 1

        # In a real system, we would deduct resources from the source and add
        # to the player's inventory. That logic belongs to the inventory service.
        # Here we just record the harvest event.

        result = HarvestResult(
            player_id=player_id,
            resource_type=resource_type,
            amount=actual_amount,
        )
        # Persist to a harvest log table (not defined in this chunk; would be added later)
        # self.session.add(result)  # Uncomment when a DB model exists
        # self.session.commit()
        return result