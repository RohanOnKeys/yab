"""
Public exports for the partial abstraction package.
"""

from .partial import PartialBuildError, build_partial

__all__ = [
    "PartialBuildError",
    "build_partial",
]
