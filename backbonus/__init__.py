# backbonus/__init__.py
"""
BackBonus: Advanced Mol2 Atom Correspondence Tool

A comprehensive tool for determining atom-wise correspondence between molecular
structures with support for multiple atom type systems.
"""

__author__ = "Michele Bonus"
__copyright__ = "Copyright 2025, BackBonus"
__credits__ = ["Michele Bonus"]
__license__ = "MIT"
__version__ = "0.6.0"
__maintainer__ = "Michele Bonus"
__email__ = "Michele.Bonus@hhu.de"
__status__ = "Development"

from .core.molecule import Atom, Bond, Molecule, AtomTypeSystem
from .core.parser import Mol2Parser
from .core.correspondence import AtomCorrespondence, CorrespondenceResult, MatchingStrategy
from .core.writer import Mol2Writer
from .core.bond_detection import BondDetector
from .atom_types.mapper import AtomTypeMapper

__all__ = [
    'Atom', 'Bond', 'Molecule', 'AtomTypeSystem',
    'Mol2Parser', 'Mol2Writer',
    'AtomCorrespondence', 'CorrespondenceResult', 'MatchingStrategy',
    'AtomTypeMapper', 'BondDetector'
]

