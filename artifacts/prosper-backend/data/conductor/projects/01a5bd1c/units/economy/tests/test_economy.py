"""Unit tests for the economy service."""

import unittest

from economy import (
    EconomyService,
    TradeService,
    MarketService,
    OrderType,
)


class TestEconomyService(unittest.TestCase):
    def setUp(self):
        self.economy = EconomyService()
        self.economy.register_currency("GOLD", "Gold", "G", 0)
        self.economy.register_currency("SILVER", "Silver", "S", 0)
        self.economy.register_item("sword", "Sword", "A basic sword", stackable=False, max_stack=1)
        self.economy.register_item("potion", "Potion", "Heals 10 HP", stackable=True, max_stack=99)

    def test_credit_and_debit_currency(self):
        self.economy.credit_currency("player1", "GOLD", 100)
        self.assertEqual(self.economy.get_wallet("player1").get_balance("GOLD"), 100)
        self.economy.debit_currency("player1", "GOLD", 30)
        self.assertEqual(self.economy.get_wallet("player1").get_balance("GOLD"), 70)

    def test_insufficient_funds(self):
        self.economy.credit_currency("player1", "GOLD", 10)
        with self.assertRaises(ValueError):
            self.economy.debit_currency("player1", "GOLD", 20)

    def test_transfer_currency(self):
        self.economy.credit_currency("player1", "GOLD", 50)
        self.economy.transfer_currency("player1", "player2", "GOLD", 20)
        self.assertEqual(self.economy.get_wallet("player1").get_balance("GOLD"), 30)
        self.assertEqual(self.economy.get_wallet("player2").get_balance("GOLD"), 20)

    def test_add_remove_item(self):
        self.economy.add_item("player1", "potion", 5)
        self.assertEqual(self.economy.get_inventory("player1").get_quantity("potion"), 5)
        self.economy.remove_item("player1", "potion", 2)
        self.assertEqual(self.economy.get_inventory("player1").get_quantity("potion"), 3)

    def test_transfer_item(self):
        self.economy.add_item("player1", "sword", 1)
        self.economy.transfer_item("player1", "player2", "sword", 1)
        self.assertEqual(self.economy.get_inventory("player1").get_quantity("sword"), 0)
        self.assertEqual(self.economy.get_inventory("player2").get_quantity("sword"), 1)


class TestTradeService(unittest.TestCase):
    def setUp(self):
        self.economy = EconomyService()
        self.economy.register_currency("GOLD", "Gold", "G", 0)
        self.economy.register_item("potion", "Potion", "Heals", stackable=True, max_stack=99)
        self.trade = TradeService(self.economy)

    def test_trade_accept(self):
        self.economy.credit_currency("alice", "GOLD", 100)
        self.economy.add_item("bob", "potion", 10)

        offer = self.trade.create_offer(
            initiator_id="alice",
            target_id="bob",
            initiator_currency={"GOLD": 50},
            initiator_items={},
            target_currency={},
            target_items={"potion": 5},
        )
        self.trade.accept_offer(offer.id, "bob")

        self.assertEqual(self.economy.get_wallet("alice").get_balance("GOLD"), 50)
        self.assertEqual(self.economy.get_wallet("bob").get_balance("GOLD"), 50)
        self.assertEqual(self.economy.get_inventory("alice").get_quantity("potion"), 5)
        self.assertEqual(self.economy.get_inventory("bob").get_quantity("potion"), 5)

    def test_trade_insufficient_resources(self):
        self.economy.credit_currency("alice", "GOLD", 10)
        self.economy.add_item("bob", "potion", 1)

        offer = self.trade.create_offer(
            initiator_id="alice",
            target_id="bob",
            initiator_currency={"GOLD": 50},
            initiator_items={},
            target_currency={},
            target_items={"potion": 1},
        )
        with self.assertRaises(ValueError):
            self.trade.accept_offer(offer.id, "bob")


class TestMarketService(unittest.TestCase):
    def setUp(self):
        self.economy = EconomyService()
        self.economy.register_currency("GOLD", "Gold", "G", 0)
        self.economy.register_item("potion", "Potion", "Heals", stackable=True, max_stack=99)
        self.market = MarketService(self.economy)

    def test_market_match(self):
        # Seller places sell order for 10 potions at 5 gold each
        self.economy.add_item("seller", "potion", 10)
        sell_order = self.market.place_order(
            OrderType.SELL, "seller", "potion", 10, 5, "GOLD"
        )
        self.assertEqual(sell_order.status, "open")

        # Buyer places buy order for 10 potions at 5 gold each
        self.economy.credit_currency("buyer", "GOLD", 50)
        buy_order = self.market.place_order(
            OrderType.BUY, "buyer", "potion", 10, 5, "GOLD"
        )
        self.assertEqual(buy_order.status, "filled")
        self.assertEqual(sell_order.status, "filled")

        # Check balances and inventories
        self.assertEqual(self.economy.get_wallet("seller").get_balance("GOLD"), 50)
        self.assertEqual(self.economy.get_wallet("buyer").get_balance("GOLD"), 0)
        self.assertEqual(self.economy.get_inventory("seller").get_quantity("potion"), 0)
        self.assertEqual(self.economy.get_inventory("buyer").get_quantity("potion"), 10)

    def test_market_partial_match(self):
        # Seller sells 10 potions at 5 gold
        self.economy.add_item("seller", "potion", 10)
        sell_order = self.market.place_order(
            OrderType.SELL, "seller", "potion", 10, 5, "GOLD"
        )
        # Buyer buys 4 potions at 5 gold
        self.economy.credit_currency("buyer", "GOLD", 20)
        buy_order = self.market.place_order(
            OrderType.BUY, "buyer", "potion", 4, 5, "GOLD"
        )
        self.assertEqual(buy_order.status, "filled")
        self.assertEqual(sell_order.status, "open")
        self.assertEqual(sell_order.filled_quantity, 4)

        # Seller still has 6 potions
        self.assertEqual(self.economy.get_inventory("seller").get_quantity("potion"), 6)
        self.assertEqual(self.economy.get_inventory("buyer").get_quantity("potion"), 4)


if __name__ == "__main__":
    unittest.main()