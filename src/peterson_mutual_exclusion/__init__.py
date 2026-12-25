"""Peterson two-thread mutual exclusion algorithm without atomic hardware instructions, built from scratch."""

from .peterson import PetersonLock

__version__ = "0.1.0"

__all__ = ["PetersonLock"]
