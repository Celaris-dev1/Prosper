"""FastAPI routes for the economy simulator."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, validator
from typing import Optional, List

from .config import SimConfig
from .simulator import EconomySimulator
from .security import verify_api_key
from .rate_limit import limiter

router = APIRouter(prefix="/api/v1/economy", dependencies=[Depends(verify_api_key)])


class SimulationRequest(BaseModel):
    """Request body for running a simulation."""
    num_players: int = Field(1000, ge=1, le=100000)
    initial_money: float = Field(1000.0, ge=0)
    ticks: int = Field(365, ge=1, le=10000)
    upgrade_base_cost: float = Field(100.0, gt=0)
    upgrade_cost_growth: float = Field(1.1, gt=1.0)
    upgrade_income_multiplier: float = Field(0.05, ge=0, le=1)
    base_income: float = Field(10.0, ge=0)
    spending_rate: float = Field(0.3, ge=0, le=1)
    inflation_anchor: float = Field(0.02, ge=0)
    random_seed: int = Field(42, ge=0)
    events: Optional[List[dict]] = None

    @validator("events")
    def validate_events(cls, v):
        if v is None:
            return []
        for event in v:
            if "tick" not in event:
                raise ValueError("Each event must have a 'tick'")
            if "type" not in event:
                raise ValueError("Each event must have a 'type'")
            allowed_types = {"market_crash", "stimulus"}
            if event["type"] not in allowed_types:
                raise ValueError(f"Event type must be one of {allowed_types}")
        return v


class SimulationResponse(BaseModel):
    """Response schema."""
    result: dict


@router.post("/simulate", response_model=SimulationResponse)
@limiter.limit("10/minute")
async def run_simulation(request: SimulationRequest):
    """Run a single Monte Carlo simulation with given parameters."""
    try:
        config = SimConfig(
            num_players=request.num_players,
            initial_money=request.initial_money,
            ticks=request.ticks,
            upgrade_base_cost=request.upgrade_base_cost,
            upgrade_cost_growth=request.upgrade_cost_growth,
            upgrade_income_multiplier=request.upgrade_income_multiplier,
            base_income=request.base_income,
            spending_rate=request.spending_rate,
            inflation_anchor=request.inflation_anchor,
            random_seed=request.random_seed,
            events=request.events,
        )
        sim = EconomySimulator(config)
        result = sim.run()
        return SimulationResponse(result=result.to_dict())
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/simulate/monte-carlo", response_model=List[SimulationResponse])
@limiter.limit("5/minute")
async def run_monte_carlo(request: SimulationRequest, runs: int = 10):
    """Run multiple simulations with varying seeds."""
    if not 1 <= runs <= 100:
        raise HTTPException(status_code=422, detail="runs must be between 1 and 100")
    try:
        config = SimConfig(
            num_players=request.num_players,
            initial_money=request.initial_money,
            ticks=request.ticks,
            upgrade_base_cost=request.upgrade_base_cost,
            upgrade_cost_growth=request.upgrade_cost_growth,
            upgrade_income_multiplier=request.upgrade_income_multiplier,
            base_income=request.base_income,
            spending_rate=request.spending_rate,
            inflation_anchor=request.inflation_anchor,
            random_seed=request.random_seed,
            events=request.events,
        )
        sim = EconomySimulator(config)
        results = sim.run_monte_carlo(runs)
        return [SimulationResponse(result=r.to_dict()) for r in results]
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))