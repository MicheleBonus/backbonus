"""Tests for the Mol2Parser module."""

import pytest
from pathlib import Path
import tempfile

from backbonus.core.parser import Mol2Parser
from backbonus.core.molecule import Molecule, AtomTypeSystem


class TestMol2Parser:
    """Test cases for Mol2Parser."""
    
    @pytest.fixture
    def sample_mol2_content(self):
        """Sample mol2 file content for testing."""
        return """@<TRIPOS>MOLECULE
TestMolecule
4 3 1 0 0
SMALL
NO_CHARGES

@<TRIPOS>ATOM
1 C1    0.0000    0.0000    0.0000 C.3    1 MOL  0.0000
2 C2    1.5000    0.0000    0.0000 C.3    1 MOL  0.0000
3 H1   -0.5000    0.5000    0.5000 H      1 MOL  0.0000
4 H2   -0.5000   -0.5000   -0.5000 H      1 MOL  0.0000
@<TRIPOS>BOND
1    1    2    1
2    1    3    1
3    1    4    1
"""
    
    @pytest.fixture
    def sample_mol2_file(self, sample_mol2_content):
        """Create a temporary mol2 file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.mol2', delete=False) as f:
            f.write(sample_mol2_content)
            temp_path = Path(f.name)
        yield temp_path
        temp_path.unlink()  # Clean up
    
    def test_parse_basic_mol2(self, sample_mol2_file):
        """Test parsing a basic mol2 file."""
        parser = Mol2Parser(sample_mol2_file)
        molecule = parser.parse()
        
        assert isinstance(molecule, Molecule)
        assert molecule.name == "TestMolecule"
        assert molecule.atom_count == 4
        assert molecule.bond_count == 3
    
    def test_parse_atoms(self, sample_mol2_file):
        """Test atom parsing."""
        parser = Mol2Parser(sample_mol2_file)
        molecule = parser.parse()
        
        # Check first atom
        atom1 = molecule.atoms[1]
        assert atom1.name == "C1"
        assert atom1.type == "C.3"
        assert atom1.element == "C"
        assert atom1.coords[0] == 0.0
        
        # Check hydrogen
        atom3 = molecule.atoms[3]
        assert atom3.name == "H1"
        assert atom3.type == "H"
        assert atom3.element == "H"
    
    def test_parse_bonds(self, sample_mol2_file):
        """Test bond parsing."""
        parser = Mol2Parser(sample_mol2_file)
        molecule = parser.parse()
        
        # Check first bond
        bond1 = molecule.bonds[0]
        assert bond1.atom1 == 1
        assert bond1.atom2 == 2
        assert bond1.type == "1"
        assert bond1.order == 1.0
    
    def test_detect_type_system(self, sample_mol2_file):
        """Test atom type system detection."""
        parser = Mol2Parser(sample_mol2_file)
        molecule = parser.parse()
        
        # Should detect SYBYL from C.3 notation
        assert molecule.type_system == AtomTypeSystem.SYBYL
    
    def test_file_not_found(self):
        """Test handling of non-existent file."""
        parser = Mol2Parser(Path("nonexistent.mol2"))
        with pytest.raises(FileNotFoundError):
            parser.parse()
    
    def test_empty_file(self):
        """Test handling of empty file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.mol2', delete=False) as f:
            f.write("")
            temp_path = Path(f.name)
        
        try:
            parser = Mol2Parser(temp_path)
            with pytest.raises(ValueError, match="No atoms found"):
                parser.parse()
        finally:
            temp_path.unlink()
    
    def test_bond_detection(self, sample_mol2_file):
        """Test automatic bond detection."""
        parser = Mol2Parser(sample_mol2_file, detect_bonds=True)
        molecule = parser.parse()
        
        # Should have bonds detected
        assert molecule.bond_count >= 3
        
        # Check connectivity is calculated
        assert molecule.atoms[1].connectivity > 0
