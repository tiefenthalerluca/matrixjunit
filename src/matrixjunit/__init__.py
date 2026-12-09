"""Compare JUnit test identities across CI environments."""
from .core import InputError, Row, TestId, compare, read_report

__all__ = ["InputError", "Row", "TestId", "compare", "read_report"]
__version__ = "0.1.0"
