"""Pytest configuration and fixtures."""

import pytest
from pathlib import Path
import tempfile
import numpy as np

from backbonus.core.molecule import Molecule, Atom, Bond, AtomTypeSystem


@pytest.fixture
def sample_molecule_sybyl():
    """Create a sample molecule with SYBYL atom types."""
    mol = Molecule(name="TestMolecule", type_system=AtomTypeSystem.SYBYL)
    
    # Add atoms (simple methane-like structure)
    mol.atoms[1] = Atom(
        id=1, name="C1", coords=np.array([0.0, 0.0, 0.0]),
        type="C.3", element="C"
    )
    mol.atoms[2] = Atom(
        id=2, name="H1", coords=np.array([1.0, 0.0, 0.0]),
        type="H", element="H"
    )
    mol.atoms[3] = Atom(
        id=3, name="H2", coords=np.array([0.0, 1.0, 0.0]),
        type="H", element="H"
    )
    mol.atoms[4] = Atom(
        id=4, name="H3", coords=np.array([0.0, 0.0, 1.0]),
        type="H", element="H"
    )
    mol.atoms[5] = Atom(
        id=5, name="H4", coords=np.array([-1.0, 0.0, 0.0]),
        type="H", element="H"
    )
    
    # Add bonds
    mol.bonds = [
        Bond(id=1, atom1=1, atom2=2, type="1"),
        Bond(id=2, atom1=1, atom2=3, type="1"),
        Bond(id=3, atom1=1, atom2=4, type="1"),
        Bond(id=4, atom1=1, atom2=5, type="1"),
    ]
    
    mol.calculate_connectivity()
    return mol


@pytest.fixture
def sample_molecule_gaff():
    """Create a sample molecule with GAFF atom types."""
    mol = Molecule(name="TestMolecule_GAFF", type_system=AtomTypeSystem.GAFF)
    
    # Same structure but with GAFF types
    mol.atoms[1] = Atom(
        id=1, name="C1", coords=np.array([0.0, 0.0, 0.0]),
        type="c3", element="C"
    )
    mol.atoms[2] = Atom(
        id=2, name="H1", coords=np.array([1.0, 0.0, 0.0]),
        type="hc", element="H"
    )
    mol.atoms[3] = Atom(
        id=3, name="H2", coords=np.array([0.0, 1.0, 0.0]),
        type="hc", element="H"
    )
    mol.atoms[4] = Atom(
        id=4, name="H3", coords=np.array([0.0, 0.0, 1.0]),
        type="hc", element="H"
    )
    mol.atoms[5] = Atom(
        id=5, name="H4", coords=np.array([-1.0, 0.0, 0.0]),
        type="hc", element="H"
    )
    
    # Add bonds
    mol.bonds = [
        Bond(id=1, atom1=1, atom2=2, type="1"),
        Bond(id=2, atom1=1, atom2=3, type="1"),
        Bond(id=3, atom1=1, atom2=4, type="1"),
        Bond(id=4, atom1=1, atom2=5, type="1"),
    ]
    
    mol.calculate_connectivity()
    return mol


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)
