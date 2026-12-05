"""Named market-source failures preserve their underlying exception cause."""


class YahooSourceError(ValueError):
    pass
