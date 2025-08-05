# backbonus/utils/exceptions.py
"""
Custom exceptions for BackBonus.
"""


class BackBonusError(Exception):
    """Base exception for BackBonus."""
    pass


class Mol2ParseError(BackBonusError):
    """Raised when mol2 file parsing fails."""
    pass


class CorrespondenceError(BackBonusError):
    """Raised when atom correspondence cannot be determined."""
    pass


class AtomTypeError(BackBonusError):
    """Raised when atom type operations fail."""
    pass


if __name__ == "__main__":
    main()
