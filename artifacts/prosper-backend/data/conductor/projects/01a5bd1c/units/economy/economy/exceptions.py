class EconomyError(Exception):
    """Base exception for economy service."""

class CurrencyNotFoundError(EconomyError):
    pass

class WalletNotFoundError(EconomyError):
    pass

class InsufficientFundsError(EconomyError):
    pass

class InvalidAmountError(EconomyError):
    pass

class DuplicateCurrencyError(EconomyError):
    pass

class DuplicateWalletError(EconomyError):
    pass