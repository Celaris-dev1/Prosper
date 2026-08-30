"""Business logic for the economy service."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from .models import (
    Currency,
    Inventory,
    Item,
    MarketOrder,
    OrderType,
    TradeOffer,
    Transaction,
    Wallet,
)


class EconomyService:
    """Core economy operations: wallets, inventories, transactions."""

    def __init__(self) -> None:
        self.currencies: Dict[str, Currency] = {}
        self.items: Dict[str, Item] = {}
        self.wallets: Dict[str, Wallet] = {}
        self.inventories: Dict[str, Inventory] = {}
        self.transactions: List[Transaction] = []

    # --- Currency management ---
    def register_currency(self, code: str, name: str, symbol: str = "", decimals: int = 2) -> Currency:
        """Register a new currency."""
        if code in self.currencies:
            raise ValueError(f"Currency {code} already exists")
        currency = Currency(code=code, name=name, symbol=symbol, decimals=decimals)
        self.currencies[code] = currency
        return currency

    def get_currency(self, code: str) -> Currency:
        """Get a currency by code."""
        if code not in self.currencies:
            raise KeyError(f"Currency {code} not found")
        return self.currencies[code]

    # --- Item management ---
    def register_item(self, item_id: str, name: str, description: str = "",
                      stackable: bool = True, max_stack: int = 1, weight: float = 0.0) -> Item:
        """Register a new item."""
        if item_id in self.items:
            raise ValueError(f"Item {item_id} already exists")
        item = Item(
            id=item_id,
            name=name,
            description=description,
            stackable=stackable,
            max_stack=max_stack,
            weight=weight,
        )
        self.items[item_id] = item
        return item

    def get_item(self, item_id: str) -> Item:
        """Get an item by id."""
        if item_id not in self.items:
            raise KeyError(f"Item {item_id} not found")
        return self.items[item_id]

    # --- Wallet operations ---
    def get_wallet(self, player_id: str) -> Wallet:
        """Get or create a wallet for a player."""
        if player_id not in self.wallets:
            self.wallets[player_id] = Wallet(owner_id=player_id)
        return self.wallets[player_id]

    def credit_currency(self, player_id: str, currency_code: str, amount: int, description: str = "") -> Transaction:
        """Add currency to a player's wallet."""
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.get_currency(currency_code)  # validate currency exists
        wallet = self.get_wallet(player_id)
        wallet.add(currency_code, amount)
        tx = Transaction(
            to_owner=player_id,
            currency_code=currency_code,
            amount=amount,
            description=description,
        )
        self.transactions.append(tx)
        return tx

    def debit_currency(self, player_id: str, currency_code: str, amount: int, description: str = "") -> Transaction:
        """Remove currency from a player's wallet."""
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.get_currency(currency_code)
        wallet = self.get_wallet(player_id)
        wallet.subtract(currency_code, amount)
        tx = Transaction(
            from_owner=player_id,
            currency_code=currency_code,
            amount=amount,
            description=description,
        )
        self.transactions.append(tx)
        return tx

    def transfer_currency(self, from_player: str, to_player: str, currency_code: str, amount: int,
                          description: str = "") -> Transaction:
        """Transfer currency between two players."""
        if amount <= 0:
            raise ValueError("Amount must be positive")
        self.get_currency(currency_code)
        from_wallet = self.get_wallet(from_player)
        to_wallet = self.get_wallet(to_player)
        from_wallet.subtract(currency_code, amount)
        to_wallet.add(currency_code, amount)
        tx = Transaction(
            from_owner=from_player,
            to_owner=to_player,
            currency_code=currency_code,
            amount=amount,
            description=description,
        )
        self.transactions.append(tx)
        return tx

    # --- Inventory operations ---
    def get_inventory(self, player_id: str) -> Inventory:
        """Get or create an inventory for a player."""
        if player_id not in self.inventories:
            self.inventories[player_id] = Inventory(owner_id=player_id)
        return self.inventories[player_id]

    def add_item(self, player_id: str, item_id: str, quantity: int, description: str = "") -> Transaction:
        """Add items to a player's inventory."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        item = self.get_item(item_id)
        inv = self.get_inventory(player_id)
        inv.add(item_id, quantity, max_stack=item.max_stack)
        tx = Transaction(
            to_owner=player_id,
            item_id=item_id,
            amount=quantity,
            description=description,
        )
        self.transactions.append(tx)
        return tx

    def remove_item(self, player_id: str, item_id: str, quantity: int, description: str = "") -> Transaction:
        """Remove items from a player's inventory."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        self.get_item(item_id)
        inv = self.get_inventory(player_id)
        inv.remove(item_id, quantity)
        tx = Transaction(
            from_owner=player_id,
            item_id=item_id,
            amount=quantity,
            description=description,
        )
        self.transactions.append(tx)
        return tx

    def transfer_item(self, from_player: str, to_player: str, item_id: str, quantity: int,
                      description: str = "") -> Transaction:
        """Transfer items between two players."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        self.get_item(item_id)
        from_inv = self.get_inventory(from_player)
        to_inv = self.get_inventory(to_player)
        from_inv.remove(item_id, quantity)
        to_inv.add(item_id, quantity, max_stack=self.get_item(item_id).max_stack)
        tx = Transaction(
            from_owner=from_player,
            to_owner=to_player,
            item_id=item_id,
            amount=quantity,
            description=description,
        )
        self.transactions.append(tx)
        return tx


class TradeService:
    """Handles player-to-player trade offers."""

    def __init__(self, economy: EconomyService) -> None:
        self.economy = economy
        self.offers: Dict[str, TradeOffer] = {}

    def create_offer(self, initiator_id: str, target_id: str,
                     initiator_currency: Dict[str, int],
                     initiator_items: Dict[str, int],
                     target_currency: Dict[str, int],
                     target_items: Dict[str, int]) -> TradeOffer:
        """Create a new trade offer."""
        if initiator_id == target_id:
            raise ValueError("Cannot trade with yourself")
        # Validate all currencies and items exist
        for code in initiator_currency:
            self.economy.get_currency(code)
        for code in target_currency:
            self.economy.get_currency(code)
        for item_id in initiator_items:
            self.economy.get_item(item_id)
        for item_id in target_items:
            self.economy.get_item(item_id)

        offer = TradeOffer(
            initiator_id=initiator_id,
            target_id=target_id,
            initiator_currency=initiator_currency,
            initiator_items=initiator_items,
            target_currency=target_currency,
            target_items=target_items,
        )
        self.offers[offer.id] = offer
        return offer

    def accept_offer(self, offer_id: str, player_id: str) -> TradeOffer:
        """Accept a trade offer. Only the target can accept."""
        offer = self.offers.get(offer_id)
        if not offer:
            raise KeyError("Offer not found")
        if offer.status != "pending":
            raise ValueError("Offer is not pending")
        if player_id != offer.target_id:
            raise PermissionError("Only the target can accept this offer")

        # Validate both sides have sufficient resources
        self._validate_offer_resources(offer)

        # Execute transfers
        # Initiator gives currency and items to target
        for code, amount in offer.initiator_currency.items():
            self.economy.transfer_currency(
                offer.initiator_id, offer.target_id, code, amount,
                description=f"Trade {offer.id}"
            )
        for item_id, qty in offer.initiator_items.items():
            self.economy.transfer_item(
                offer.initiator_id, offer.target_id, item_id, qty,
                description=f"Trade {offer.id}"
            )
        # Target gives currency and items to initiator
        for code, amount in offer.target_currency.items():
            self.economy.transfer_currency(
                offer.target_id, offer.initiator_id, code, amount,
                description=f"Trade {offer.id}"
            )
        for item_id, qty in offer.target_items.items():
            self.economy.transfer_item(
                offer.target_id, offer.initiator_id, item_id, qty,
                description=f"Trade {offer.id}"
            )

        offer.status = "completed"
        return offer

    def decline_offer(self, offer_id: str, player_id: str) -> TradeOffer:
        """Decline a trade offer. Either party can decline."""
        offer = self.offers.get(offer_id)
        if not offer:
            raise KeyError("Offer not found")
        if offer.status != "pending":
            raise ValueError("Offer is not pending")
        if player_id not in (offer.initiator_id, offer.target_id):
            raise PermissionError("Not a party to this offer")
        offer.status = "declined"
        return offer

    def _validate_offer_resources(self, offer: TradeOffer) -> None:
        """Check that both parties have enough resources."""
        # Initiator's wallet
        init_wallet = self.economy.get_wallet(offer.initiator_id)
        for code, amount in offer.initiator_currency.items():
            if init_wallet.get_balance(code) < amount:
                raise ValueError(f"Initiator lacks {code} currency")
        init_inv = self.economy.get_inventory(offer.initiator_id)
        for item_id, qty in offer.initiator_items.items():
            if init_inv.get_quantity(item_id) < qty:
                raise ValueError(f"Initiator lacks {item_id} items")

        # Target's wallet
        tgt_wallet = self.economy.get_wallet(offer.target_id)
        for code, amount in offer.target_currency.items():
            if tgt_wallet.get_balance(code) < amount:
                raise ValueError(f"Target lacks {code} currency")
        tgt_inv = self.economy.get_inventory(offer.target_id)
        for item_id, qty in offer.target_items.items():
            if tgt_inv.get_quantity(item_id) < qty:
                raise ValueError(f"Target lacks {item_id} items")


class MarketService:
    """Handles buy/sell orders on a central market."""

    def __init__(self, economy: EconomyService) -> None:
        self.economy = economy
        self.orders: Dict[str, MarketOrder] = {}
        self._next_order_id = 0

    def place_order(self, order_type: OrderType, player_id: str, item_id: str,
                    quantity: int, price_per_unit: int, currency_code: str) -> MarketOrder:
        """Place a buy or sell order."""
        if quantity <= 0:
            raise ValueError("Quantity must be positive")
        if price_per_unit <= 0:
            raise ValueError("Price must be positive")
        self.economy.get_item(item_id)
        self.economy.get_currency(currency_code)

        order = MarketOrder(
            id=f"order_{self._next_order_id}",
            order_type=order_type,
            player_id=player_id,
            item_id=item_id,
            quantity=quantity,
            price_per_unit=price_per_unit,
            currency_code=currency_code,
        )
        self._next_order_id += 1
        self.orders[order.id] = order

        # Try to match immediately
        self._match_order(order)
        return order

    def cancel_order(self, order_id: str, player_id: str) -> MarketOrder:
        """Cancel an open order."""
        order = self.orders.get(order_id)
        if not order:
            raise KeyError("Order not found")
        if order.player_id != player_id:
            raise PermissionError("Not your order")
        if order.status != "open":
            raise ValueError("Order is not open")
        order.status = "cancelled"
        return order

    def _match_order(self, new_order: MarketOrder) -> None:
        """Match a new order against existing open orders."""
        # Find opposite orders for the same item and currency
        opposite_type = OrderType.SELL if new_order.order_type == OrderType.BUY else OrderType.BUY
        candidates = [
            o for o in self.orders.values()
            if o.status == "open"
            and o.order_type == opposite_type
            and o.item_id == new_order.item_id
            and o.currency_code == new_order.currency_code
        ]

        # Sort candidates: for buy orders, we want lowest sell price; for sell orders, highest buy price
        if new_order.order_type == OrderType.BUY:
            candidates.sort(key=lambda o: o.price_per_unit)
        else:
            candidates.sort(key=lambda o: -o.price_per_unit)

        for existing in candidates:
            if new_order.status != "open":
                break
            # Check price compatibility
            if new_order.order_type == OrderType.BUY:
                if existing.price_per_unit > new_order.price_per_unit:
                    break  # no more matching sells
            else:  # SELL
                if existing.price_per_unit < new_order.price_per_unit:
                    break  # no more matching buys

            # Determine trade quantity
            remaining_new = new_order.quantity - new_order.filled_quantity
            remaining_existing = existing.quantity - existing.filled_quantity
            trade_qty = min(remaining_new, remaining_existing)

            # Execute trade
            self._execute_trade(new_order, existing, trade_qty)

    def _execute_trade(self, buy_order: MarketOrder, sell_order: MarketOrder, quantity: int) -> None:
        """Execute a trade between a buy and sell order."""
        # Determine price: use the sell order's price (or the buy order's? Usually the resting order's price)
        # For simplicity, use the sell order's price.
        price = sell_order.price_per_unit
        total_cost = price * quantity

        buyer = buy_order.player_id
        seller = sell_order.player_id

        # Transfer currency from buyer to seller
        self.economy.transfer_currency(
            buyer, seller, buy_order.currency_code, total_cost,
            description=f"Market trade {buy_order.id} <-> {sell_order.id}"
        )
        # Transfer items from seller to buyer
        self.economy.transfer_item(
            seller, buyer, buy_order.item_id, quantity,
            description=f"Market trade {buy_order.id} <-> {sell_order.id}"
        )

        # Update order filled quantities
        buy_order.filled_quantity += quantity
        sell_order.filled_quantity += quantity

        # Mark orders as filled if fully filled
        if buy_order.filled_quantity >= buy_order.quantity:
            buy_order.status = "filled"
        if sell_order.filled_quantity >= sell_order.quantity:
            sell_order.status = "filled"