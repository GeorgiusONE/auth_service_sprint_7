"""
Middleware для Auth Service.
"""

from .request_id import RequestIDMiddleware

__all__ = ["RequestIDMiddleware"]
