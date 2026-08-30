"""
Unit tests for the economy engine.
"""
import unittest
from market import MarketService, Resource
from resources import ResourceHarvester
from trade import TradeService, TradeType


class TestMarketService(unittest.TestCase):
    def setUp(self):
        self.service = MarketService()
        self.market = self.service.create_market("m1", "Test Market")
        self.resource = Resource(id="wood", name="Wood", base_price=10.0, supply=100, demand=50)
        self.service.add_resource("m1", self.resource)

    def test_price_simulation(self):
        initial_price = self.resource.base_price
        self.service.simulate_prices("m1", time_step=1.0)
        self.assertNotEqual(self.resource.base_price, initial_price)
        self.assertIn("wood", self.market.price_history)

    def test_adjust_supply_negative(self):
        with self.assertRaises(ValueError):
            self.service.adjust_supply("m1", "wood", -200)

    def test_add_duplicate_resource(self):
        with self.assertRaises(ValueError):
            self.service.add_resource("m1", self.resource)


class TestResourceHarvester(unittest.TestCase):
    def setUp(self):
        self.market_service = MarketService()
        self.market = self.market_service.create_market("m1", "Test Market")
        self.resource = Resource(id="iron", name="Iron", base_price=20.0, supply=50, demand=10)
        self.market_service.add_resource("m1", self.resource)
        self.harvester = ResourceHarvester(self.market_service)

    def test_harvest_success(self):
        event = self.harvester.harvest("player1", "m1", "iron", 10)
        self.assertEqual(event["quantity"], 10)
        self.assertEqual(self.resource.supply, 40)

    def test_harvest_insufficient(self):
        with self.assertRaises(ValueError):
            self.harvester.harvest("player1", "m1", "iron", 100)

    def test_harvest_invalid_quantity(self):
        with self.assertRaises(ValueError):
            self.harvester.harvest("player1", "m1", "iron", 0)


class TestTradeService(unittest.TestCase):
    def setUp(self):
        self.market_service = MarketService()
        self.market = self.market_service.create_market("m1", "Test Market")
        self.resource = Resource(id="gold", name="Gold", base_price=100.0, supply=100, demand=50)
        self.market_service.add_resource("m1", self.resource)
        self.trade_service = TradeService(self.market_service)

    def test_create_offer(self):
        offer = self.trade_service.create_offer("player1", "m1", "gold", 10, 95.0, TradeType.SELL)
        self.assertEqual(offer.status.value, "open")

    def test_match_offers(self):
        sell = self.trade_service.create_offer("player1", "m1", "gold", 10, 95.0, TradeType.SELL)
        buy = self.trade_service.create_offer("player2", "m1", "gold", 10, 100.0, TradeType.BUY)
        self.assertEqual(sell.status.value, "matched")
        self.assertEqual(buy.status.value, "matched")
        self.assertEqual(self.resource.supply, 90)  # 10 sold

    def test_cancel_offer(self):
        offer = self.trade_service.create_offer("player1", "m1", "gold", 10, 95.0, TradeType.SELL)
        self.trade_service.cancel_offer(offer.id, "player1")
        self.assertEqual(offer.status.value, "closed")


if __name__ == "__main__":
    unittest.main()