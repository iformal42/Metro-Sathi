"""One exception type for problems we want to show to the rider.

Anything raised as SaathiError is turned into a JSON error by main.py with a
friendly `detail` message. Technical details go to the server log only.
"""


class SaathiError(Exception):
    """An error with a rider-friendly message and an HTTP status code."""

    def __init__(self, message: str, status_code: int = 500) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
