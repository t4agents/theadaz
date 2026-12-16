class EntitlementError(Exception):
    """The signed user entitlement is missing, malformed, expired or forged."""


class ScopeError(RuntimeError):
    """A tool ran outside a request scope, which would mean no verified user is bound."""
