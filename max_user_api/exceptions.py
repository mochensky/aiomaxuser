class MaxAPIError(Exception):
    pass


class InvalidTokenError(MaxAPIError):
    pass


class ConnectionError(MaxAPIError):
    pass


class InvalidUserAgentError(MaxAPIError):
    pass


class TimeoutError(MaxAPIError):
    pass


class InvalidResponseError(MaxAPIError):
    pass
