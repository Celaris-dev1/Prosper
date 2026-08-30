"""
FastAPI application for the Economy Engine service.
"""

from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Assume auth_server provides a dependency to get current user
from auth_server import get_current_user  # type: ignore

from . import Database
from .market import Market, OrderCreate, Order, TradeRequest, TradeResult, PriceInfo
from .resources import ResourceHarvester, ResourceNodeCreate, ResourceNode, HarvestRequest, HarvestResult

# --- Rate limiting setup ---
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(title="Economy Engine", version="1.0.0")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS (adjust origins in production)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Database and service instances ---
# In production, connection string would come from environment/config.
db = Database("economy_db")
market = Market(db)
harvester = ResourceHarvester(db)

# --- Dependency for auth ---
def require_user(user = Depends(get_current_user)):
    return user

# --- Market endpoints ---
@app.post("/market/orders", response_model=Order, dependencies=[Depends(limiter.limit("10/minute"))])
async def create_order(order: OrderCreate, user = Depends(require_user)):
    try:
        return market.create_order(user["id"], order)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/market/orders", response_model=List[Order], dependencies=[Depends(limiter.limit("30/minute"))])
async def list_orders(item_id: Optional[str] = None, side: Optional[str] = None, user = Depends(require_user)):
    try:
        return market.list_orders(item_id, side)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/market/trade", response_model=TradeResult, dependencies=[Depends(limiter.limit("10/minute"))])
async def execute_trade(trade: TradeRequest, user = Depends(require_user)):
    try:
        return market.execute_trade(user["id"], trade)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

@app.get("/market/prices", response_model=List[PriceInfo], dependencies=[Depends(limiter.limit("30/minute"))])
async def get_prices(user = Depends(require_user)):
    return market.get_prices()

@app.delete("/market/orders/{order_id}", dependencies=[Depends(limiter.limit("10/minute"))])
async def cancel_order(order_id: str, user = Depends(require_user)):
    try:
        market.cancel_order(user["id"], order_id)
        return {"status": "cancelled"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e))

# --- Resource endpoints ---
@app.post("/resources/nodes", response_model=ResourceNode, dependencies=[Depends(limiter.limit("5/minute"))])
async def create_node(node: ResourceNodeCreate, user = Depends(require_user)):
    # In a real system, only admins can create nodes. For now, any authenticated user.
    try:
        return harvester.create_node(node)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/resources/nodes", response_model=List[ResourceNode], dependencies=[Depends(limiter.limit("30/minute"))])
async def list_nodes(node_type: Optional[str] = None, user = Depends(require_user)):
    return harvester.list_nodes(node_type)

@app.post("/resources/harvest", response_model=HarvestResult, dependencies=[Depends(limiter.limit("20/minute"))])
async def harvest_resource(harvest: HarvestRequest, user = Depends(require_user)):
    try:
        return harvester.harvest(user["id"], harvest)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/resources/history", response_model=List[HarvestResult], dependencies=[Depends(limiter.limit("30/minute"))])
async def harvest_history(user = Depends(require_user)):
    return harvester.get_harvest_history(user["id"])

# --- Health check ---
@app.get("/health")
async def health():
    return {"status": "ok"}