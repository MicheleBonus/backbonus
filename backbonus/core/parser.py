# backbonus/core/parser.py
"""
Enhanced Mol2 parser with bond detection support.
"""

import re
import logging
import numpy as np
from pathlib import Path
from typing import Dict, Optional, List

from .molecule import Molecule, Atom, Bond, AtomTypeSystem
from .bond_detection import BondDetector
from ..atom_types.mapper import AtomTypeMapper


class Mol2Parser:
    """
    Enhanced parser for mol2 format files with automatic bond detection.
    
    This parser can:
    - Read standard mol2 files
    - Detect atom type system automatically
    - Detect bonds if not present in the file
    - Validate molecular structure
    """
    
    def __init__(self, filepath: Path, 
                 detect_bonds: bool = False,
                 validate: bool = True,
                 type_mapper: Optional[AtomTypeMapper] = None):
        """
        Initialize parser.
        
        Args:
            filepath: Path to mol2 file
            detect_bonds: If True, detect bonds if missing
            validate: If True, validate the molecular structure
            type_mapper: Atom type mapper for type system detection
        """
        self.filepath = Path(filepath)
        self.detect_bonds = detect_bonds
        self.validate = validate
        self.type_mapper = type_mapper or AtomTypeMapper()
        self.logger = logging.getLogger(__name__)
        
        self.molecule = Molecule(name="")
        self.bond_detector = BondDetector()
    
    def parse(self) -> Molecule:
        """
        Parse mol2 file and return molecular structure.
        
        Returns:
            Parsed molecule
            
        Raises:
            FileNotFoundError: If file doesn't exist
            ValueError: If file format is invalid
        """
        if not self.filepath.exists():
            raise FileNotFoundError(f"File not found: {self.filepath}")
        
        try:
            content = self.filepath.read_text()
        except Exception as e:
            raise IOError(f"Error reading file {self.filepath}: {str(e)}")
        
        # Split by sections
        sections = re.split(r'@<TRIPOS>', content)
        
        for section in sections:
            if section.startswith('MOLECULE'):
                self._parse_molecule_section(section)
            elif section.startswith('ATOM'):
                self._parse_atom_section(section)
            elif section.startswith('BOND'):
                self._parse_bond_section(section)
            elif section.startswith('SUBSTRUCTURE'):
                self._parse_substructure_section(section)
        
        if not self.molecule.atoms:
            raise ValueError(f"No atoms found in {self.filepath}")
        
        # Post-processing
        self._post_process()
        
        return self.molecule
    
    def _parse_molecule_section(self, section: str):
        """Parse the MOLECULE section."""
        lines = section.strip().split('\n')
        if len(lines) >= 2:
            self.molecule.name = lines[1].strip()
            
        if len(lines) >= 3:
            counts = lines[2].split()
            if len(counts) >= 2:
                # Store expected counts for validation
                self.molecule.properties['expected_atoms'] = int(counts[0])
                self.molecule.properties['expected_bonds'] = int(counts[1])
    
    def _parse_atom_section(self, section: str):
        """Parse the ATOM section."""
        lines = section.strip().split('\n')[1:]  # Skip header
        
        for line in lines:
            if not line.strip():
                continue
            
            parts = line.split()
            if len(parts) < 6:
                self.logger.warning(f"Skipping malformed atom line: {line}")
                continue
            
            try:
                atom_id = int(parts[0])
                atom_name = parts[1]
                x = float(parts[2])
                y = float(parts[3])
                z = float(parts[4])
                atom_type = parts[5]
                
                # Additional fields if present
                subst_id = int(parts[6]) if len(parts) > 6 else 1
                subst_name = parts[7] if len(parts) > 7 else "UNK"
                charge = float(parts[8]) if len(parts) > 8 else 0.0
                
                atom = Atom(
                    id=atom_id,
                    name=atom_name,
                    coords=np.array([x, y, z]),
                    type=atom_type,
                    subst_id=subst_id,
                    subst_name=subst_name,
                    charge=charge
                )
                
                self.molecule.atoms[atom_id] = atom
                
            except (ValueError, IndexError) as e:
                self.logger.warning(f"Error parsing atom line: {line}, {str(e)}")
    
    def _parse_bond_section(self, section: str):
        """Parse the BOND section."""
        lines = section.strip().split('\n')[1:]  # Skip header
        
        for line in lines:
            if not line.strip():
                continue
            
            parts = line.split()
            if len(parts) < 4:
                self.logger.warning(f"Skipping malformed bond line: {line}")
                continue
            
            try:
                bond_id = int(parts[0])
                atom1 = int(parts[1])
                atom2 = int(parts[2])
                bond_type = parts[3]
                
                # Validate bond references
                if atom1 not in self.molecule.atoms or atom2 not in self.molecule.atoms:
                    self.logger.warning(
                        f"Bond {bond_id} references non-existent atoms: {atom1}, {atom2}"
                    )
                    continue
                
                bond = Bond(
                    id=bond_id,
                    atom1=atom1,
                    atom2=atom2,
                    type=bond_type
                )
                
                self.molecule.bonds.append(bond)
                
            except (ValueError, IndexError) as e:
                self.logger.warning(f"Error parsing bond line: {line}, {str(e)}")
    
    def _parse_substructure_section(self, section: str):
        """Parse the SUBSTRUCTURE section for additional information."""
        # This section often contains residue information
        # Store for potential use
        self.molecule.properties['substructure_info'] = section.strip()
    
    def _post_process(self):
        """Post-process the parsed molecule."""
        # Detect atom type system
        atom_types = [atom.type for atom in self.molecule.atoms.values()]
        self.molecule.type_system = self.type_mapper.detect_type_system(atom_types)
        
        # Update atom type systems
        for atom in self.molecule.atoms.values():
            atom.type_system = self.molecule.type_system
        
        # Detect bonds if requested or if no bonds found
        if self.detect_bonds or not self.molecule.bonds:
            self.logger.info("Detecting bonds...")
            detected_bonds = self.bond_detector.detect_bonds(self.molecule, redetect=True)
            if not self.molecule.bonds:
                self.molecule.bonds = detected_bonds
            else:
                self.logger.info(
                    f"Found {len(self.molecule.bonds)} bonds in file, "
                    f"detected {len(detected_bonds)} bonds"
                )
        
        # Calculate connectivity
        self.molecule.calculate_connectivity()
        
        # Assign bond orders if needed
        self.bond_detector.assign_bond_orders(self.molecule)
        
        # Validate if requested
        if self.validate:
            warnings = self.bond_detector.validate_bonds(self.molecule)
            for warning in warnings:
                self.logger.warning(warning)
            
            # Check expected counts
            if 'expected_atoms' in self.molecule.properties:
                if len(self.molecule.atoms) != self.molecule.properties['expected_atoms']:
                    self.logger.warning(
                        f"Atom count mismatch: expected "
                        f"{self.molecule.properties['expected_atoms']}, "
                        f"found {len(self.molecule.atoms)}"
                    )
            
            if 'expected_bonds' in self.molecule.properties:
                if len(self.molecule.bonds) != self.molecule.properties['expected_bonds']:
                    self.logger.warning(
                        f"Bond count mismatch: expected "
                        f"{self.molecule.properties['expected_bonds']}, "
                        f"found {len(self.molecule.bonds)}"
                    )
