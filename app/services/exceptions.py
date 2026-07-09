class ServiceError(Exception):
    """Base class for expected, user-facing errors from the service layer."""


class ValidationError(ServiceError):
    pass
