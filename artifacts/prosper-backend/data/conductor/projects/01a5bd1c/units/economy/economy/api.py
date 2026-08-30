from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional
from .service import EconomyService, EconomyError
from .models import Wallet, Transaction, Item, Inventory, Listing

router = APIRouter(prefix="/economy", tags=["economy"])

# Pydantic schemas
class WalletCreate(BaseModel):
    user_id: str = Field(..., min_length=1)
    currency: str = "gold"

class WalletResponse(BaseModel):
    user_id: str
    balance: int
    currency: str

class CreditRequest(BaseModel):
    amount: int = Field(..., gt=0)

class DebitRequest(BaseModel):
    amount: int = Field(..., gt=0)

class TransferRequest(BaseModel):
    from_user: str
    to_user: str
    amount: int = Field(..., gt=0)

class ItemCreate(BaseModel):
    name: str = Field(..., min_length=1)
    description: str = ""
    base_price: int = Field(..., gt=0)

class ItemResponse(BaseModel):
    id: int
    name: str
    description: str
    base_price: int

class InventoryAdd(BaseModel):
    user_id: str
    item_id: int
    quantity: int = Field(..., gt=0)

class InventoryResponse(BaseModel):
    user_id: str
    item_id: int
    quantity: int

class ListingCreate(BaseModel):
    seller_id: str
    item_id: int
    price: int = Field(..., gt=0)
    quantity: int = Field(..., gt=0)

class ListingResponse(BaseModel):
    id: int
    seller_id: str
    item_id: int
    price: int
    quantity: int
    status: str

class BuyRequest(BaseModel):
    buyer_id: str

# Dependency to get service
def get_service(db: Session = Depends(get_db)):
    return EconomyService(db)

# We need a get_db dependency; will be provided by main.py
from .main import get_db

@router.post("/wallets", response_model=WalletResponse)
def create_wallet(req: WalletCreate, service: EconomyService = Depends(get_service)):
    try:
        wallet = service.create_wallet(req.user_id, req.currency)
        return WalletResponse(user_id=wallet.user_id, balance=wallet.balance, currency=wallet.currency)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/wallets/{user_id}", response_model=WalletResponse)
def get_wallet(user_id: str, service: EconomyService = Depends(get_service)):
    try:
        wallet = service.get_wallet(user_id)
        return WalletResponse(user_id=wallet.user_id, balance=wallet.balance, currency=wallet.currency)
    except EconomyError as e:
        raise HTTPException(status_code=404, detail=str(e))

@router.post("/wallets/{user_id}/credit", response_model=Transaction)
def credit(user_id: str, req: CreditRequest, service: EconomyService = Depends(get_service)):
    try:
        return service.credit(user_id, req.amount)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/wallets/{user_id}/debit", response_model=Transaction)
def debit(user_id: str, req: DebitRequest, service: EconomyService = Depends(get_service)):
    try:
        return service.debit(user_id, req.amount)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/transfer", response_model=Transaction)
def transfer(req: TransferRequest, service: EconomyService = Depends(get_service)):
    try:
        return service.transfer(req.from_user, req.to_user, req.amount)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/items", response_model=ItemResponse)
def create_item(req: ItemCreate, service: EconomyService = Depends(get_service)):
    try:
        item = service.create_item(req.name, req.description, req.base_price)
        return ItemResponse(id=item.id, name=item.name, description=item.description, base_price=item.base_price)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/items", response_model=List[ItemResponse])
def get_items(service: EconomyService = Depends(get_service)):
    items = service.get_items()
    return [ItemResponse(id=i.id, name=i.name, description=i.description, base_price=i.base_price) for i in items]

@router.post("/inventory", response_model=InventoryResponse)
def add_inventory(req: InventoryAdd, service: EconomyService = Depends(get_service)):
    try:
        inv = service.add_to_inventory(req.user_id, req.item_id, req.quantity)
        return InventoryResponse(user_id=inv.user_id, item_id=inv.item_id, quantity=inv.quantity)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/inventory/{user_id}", response_model=List[InventoryResponse])
def get_inventory(user_id: str, service: EconomyService = Depends(get_service)):
    invs = service.get_inventory(user_id)
    return [InventoryResponse(user_id=i.user_id, item_id=i.item_id, quantity=i.quantity) for i in invs]

@router.post("/listings", response_model=ListingResponse)
def create_listing(req: ListingCreate, service: EconomyService = Depends(get_service)):
    try:
        listing = service.create_listing(req.seller_id, req.item_id, req.price, req.quantity)
        return ListingResponse(id=listing.id, seller_id=listing.seller_id, item_id=listing.item_id,
                               price=listing.price, quantity=listing.quantity, status=listing.status)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/listings", response_model=List[ListingResponse])
def get_listings(service: EconomyService = Depends(get_service)):
    listings = service.get_listings()
    return [ListingResponse(id=l.id, seller_id=l.seller_id, item_id=l.item_id,
                            price=l.price, quantity=l.quantity, status=l.status) for l in listings]

@router.post("/listings/{listing_id}/buy", response_model=Transaction)
def buy_listing(listing_id: int, req: BuyRequest, service: EconomyService = Depends(get_service)):
    try:
        return service.buy_listing(listing_id, req.buyer_id)
    except EconomyError as e:
        raise HTTPException(status_code=400, detail=str(e))