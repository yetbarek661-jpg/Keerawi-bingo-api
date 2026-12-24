class BingoError(Exception):
    pass

class InsufficientBalance(BingoError):
    pass

class CardNotAvailable(BingoError):
    pass

class GameAlreadyRunning(BingoError):
    pass

class Unauthorized(BingoError):
    pass

class RateLimitExceeded(BingoError):
    pass
