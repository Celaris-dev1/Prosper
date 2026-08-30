from abc import ABC, abstractmethod
from typing import List, Optional
from .models import Currency, Wallet, Transaction
from .exceptions import DuplicateCurrencyError, DuplicateWalletError, WalletNotFoundError

class Storage(ABC):
    @abstractmethod
    def create_currency(self, currency: Currency) -> None: ...
    @abstractmethod
    def get_currency(self, code: str) -> Optional[Currency]: ...
    @abstractmethod
    def list_currencies(self) -> List[Currency]: ...
    @abstractmethod
    def create_wallet(self, wallet: Wallet) -> None: ...
    @abstractmethod
    def get_wallet(self, wallet_id: str) -> Optional[Wallet]: ...
    @abstractmethod
    def update_wallet_balance(self, wallet_id: str, new_balance: int) -> None: ...
    @abstractmethod
    def create_transaction(self, transaction: Transaction) -> None: ...
    @abstractmethod
    def get_transactions_for_wallet(self, wallet_id: str) -> List[Transaction]: ...

class InMemoryStorage(Storage):
    def __init__(self):
        self._currencies = {}
        self._wallets = {}
        self._transactions = []

    def create_currency(self, currency: Currency) -> None:
        if currency.code in self._currencies:
            raise DuplicateCurrencyError(f"Currency {currency.code} already exists")
        self._currencies[currency.code] = currency

    def get_currency(self, code: str) -> Optional[Currency]:
        return self._currencies.get(code)

    def list_currencies(self) -> List[Currency]:
        return list(self._currencies.values())

    def create_wallet(self, wallet: Wallet) -> None:
        if wallet.id in self._wallets:
            raise DuplicateWalletError(f"Wallet {wallet.id} already exists")
        self._wallets[wallet.id] = wallet

    def get_wallet(self, wallet_id: str) -> Optional[Wallet]:
        return self._wallets.get(wallet_id)

    def update_wallet_balance(self, wallet_id: str, new_balance: int) -> None:
        if wallet_id not in self._wallets:
            raise WalletNotFoundError(f"Wallet {wallet_id} not found")
        self._wallets[wallet_id].balance = new_balance

    def create_transaction(self, transaction: Transaction) -> None:
        self._transactions.append(transaction)

    def get_transactions_for_wallet(self, wallet_id: str) -> List[Transaction]:
        return [
            t for t in self._transactions
            if t.from_wallet_id == wallet_id or t.to_wallet_id == wallet_id
        ]