# backbonus/core/bond_detection.py
"""
Bond detection algorithms for molecular structures.

This module implements bond detection based on atomic distances and covalent radii,
similar to the approach used in Antechamber.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
import logging
from pathlib import Path

from .molecule import Atom, Bond, Molecule


@dataclass
class ElementData:
    """Properties of chemical elements for bond detection."""
    symbol: str
    atomic_num: int
    covalent_radius: float
    max_bonds: int  # Maximum number of bonds typically formed


class BondDetector:
    """
    Detects bonds between atoms based on distances and covalent radii.
    
    This implementation is inspired by Antechamber's bond detection algorithm,
    using covalent radii and distance thresholds to determine connectivity.
    """
    
    # Default covalent radii (in Angstroms) from CONNECT.TPL
    DEFAULT_RADII = {
        'H': 0.30, 'D': 0.30, 'C': 0.85, 'N': 0.78, 'O': 0.73, 'F': 0.64,
        'Na': 0.97, 'Mg': 0.66, 'P': 1.08, 'S': 1.04, 'Cl': 0.99, 'K': 1.33,
        'Ca': 0.99, 'Fe': 0.74, 'Mn': 0.80, 'Cu': 0.96, 'Zn': 0.74, 'Br': 1.14,
        'I': 1.33, 'Si': 1.11, 'Al': 0.64, 'Li': 0.85, 'Be': 0.56, 'B': 0.39,
        'Sc': 0.84, 'Ti': 0.77, 'V': 0.74, 'Cr': 0.72, 'Co': 0.79, 'Ni': 0.79,
        'Ga': 0.72, 'Ge': 0.82, 'As': 1.13, 'Se': 1.12, 'Sr': 1.25, 'Ba': 1.41,
        'Ru': 0.78, 'Rh': 0.76, 'Pd': 0.95, 'Ag': 1.02, 'Cd': 1.03, 'Pt': 0.89,
        'Au': 1.42, 'Hg': 1.26, 'Tl': 1.55, 'Pb': 1.26
    }
    
    # Maximum number of bonds for common elements
    MAX_BONDS = {
        'H': 1, 'C': 4, 'N': 4, 'O': 3, 'F': 1, 'S': 6, 'P': 6,
        'Cl': 1, 'Br': 1, 'I': 1, 'Si': 4, 'B': 4, 'Al': 4
    }
    
    def __init__(self, tolerance: float = 0.45, max_bond_length: float = 3.0):
        """
        Initialize bond detector.
        
        Args:
            tolerance: Additional tolerance factor for bond detection (Angstroms)
            max_bond_length: Maximum possible bond length to consider (Angstroms)
        """
        self.tolerance = tolerance
        self.max_bond_length = max_bond_length
        self.logger = logging.getLogger(__name__)
        
        # Load custom radii if available
        self.covalent_radii = self.DEFAULT_RADII.copy()
        self._load_connect_template()
    
    def _load_connect_template(self):
        """Load covalent radii from CONNECT.TPL if available."""
        try:
            connect_file = Path(__file__).parent.parent / "atom_types" / "data" / "CONNECT.TPL"
            if connect_file.exists():
                with open(connect_file, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if not line or line.startswith('//'):
                            continue
                        
                        parts = line.split()
                        if len(parts) >= 3:
                            element = parts[0]
                            try:
                                radius = float(parts[2])
                                self.covalent_radii[element.upper()] = radius
                            except ValueError:
                                continue
        except Exception as e:
            self.logger.debug(f"Could not load CONNECT.TPL: {e}")
    
    def detect_bonds(self, molecule: Molecule, redetect: bool = True) -> List[Bond]:
        """
        Detect bonds in a molecule based on atomic distances.
        
        Args:
            molecule: The molecule to analyze
            redetect: If True, ignore existing bonds and detect from scratch
            
        Returns:
            List of detected bonds
        """
        if not redetect and molecule.bonds:
            return molecule.bonds
        
        bonds = []
        bond_id = 1
        atoms = list(molecule.atoms.values())
        n_atoms = len(atoms)
        
        # Track number of bonds for each atom
        bond_count = {atom.id: 0 for atom in atoms}
        
        # Check all atom pairs
        for i in range(n_atoms):
            atom1 = atoms[i]
            max_bonds1 = self.MAX_BONDS.get(atom1.element, 6)
            
            for j in range(i + 1, n_atoms):
                atom2 = atoms[j]
                max_bonds2 = self.MAX_BONDS.get(atom2.element, 6)
                
                # Check if atoms can form more bonds
                if (bond_count[atom1.id] >= max_bonds1 or 
                    bond_count[atom2.id] >= max_bonds2):
                    continue
                
                # Calculate distance
                distance = atom1.distance_to(atom2)
                
                # Skip if too far apart
                if distance > self.max_bond_length:
                    continue
                
                # Check if within bonding distance
                if self._is_bonded(atom1, atom2, distance):
                    # Determine bond type
                    bond_type = self._determine_bond_type(atom1, atom2, distance)
                    
                    bond = Bond(
                        id=bond_id,
                        atom1=atom1.id,
                        atom2=atom2.id,
                        type=bond_type
                    )
                    bonds.append(bond)
                    bond_id += 1
                    
                    # Update bond counts
                    bond_count[atom1.id] += 1
                    bond_count[atom2.id] += 1
        
        # Update atom connectivity
        for atom in atoms:
            atom.connectivity = bond_count[atom.id]
        
        return bonds
    
    def _is_bonded(self, atom1: Atom, atom2: Atom, distance: float) -> bool:
        """
        Determine if two atoms are bonded based on distance and covalent radii.
        
        Args:
            atom1: First atom
            atom2: Second atom
            distance: Distance between atoms
            
        Returns:
            True if atoms are bonded
        """
        # Get covalent radii
        radius1 = self.covalent_radii.get(atom1.element.upper(), 1.5)
        radius2 = self.covalent_radii.get(atom2.element.upper(), 1.5)
        
        # Maximum bonding distance
        max_dist = radius1 + radius2 + self.tolerance
        
        return distance <= max_dist
    
    def _determine_bond_type(self, atom1: Atom, atom2: Atom, distance: float) -> str:
        """
        Determine bond type based on atoms and distance.
        
        This is a simplified version - more sophisticated implementations
        would consider hybridization, formal charges, etc.
        
        Args:
            atom1: First atom
            atom2: Second atom
            distance: Distance between atoms
            
        Returns:
            Bond type string
        """
        # Get typical bond lengths for different bond orders
        # These are approximate values
        elem_pair = tuple(sorted([atom1.element, atom2.element]))
        
        # Common bond lengths (Angstroms)
        typical_lengths = {
            ('C', 'C'): {'1': 1.54, '2': 1.34, '3': 1.20, 'ar': 1.40},
            ('C', 'N'): {'1': 1.47, '2': 1.29, '3': 1.16, 'ar': 1.34},
            ('C', 'O'): {'1': 1.43, '2': 1.23},
            ('C', 'S'): {'1': 1.82, '2': 1.71},
            ('N', 'N'): {'1': 1.45, '2': 1.25, '3': 1.10},
            ('N', 'O'): {'1': 1.40, '2': 1.21},
            ('O', 'O'): {'1': 1.48, '2': 1.21},
            ('S', 'S'): {'1': 2.05, '2': 1.89},
            ('C', 'H'): {'1': 1.09},
            ('N', 'H'): {'1': 1.01},
            ('O', 'H'): {'1': 0.96},
            ('S', 'H'): {'1': 1.34}
        }
        
        # Check if we have data for this element pair
        if elem_pair in typical_lengths:
            lengths = typical_lengths[elem_pair]
            
            # Find closest bond type
            best_type = '1'
            min_diff = float('inf')
            
            for bond_type, typical_length in lengths.items():
                diff = abs(distance - typical_length)
                if diff < min_diff:
                    min_diff = diff
                    best_type = bond_type
            
            return best_type
        
        # Default to single bond
        return '1'
    
    def assign_bond_orders(self, molecule: Molecule, use_connectivity: bool = True):
        """
        Assign or refine bond orders based on molecular structure.
        
        This method attempts to assign proper bond orders considering:
        - Total valence electrons
        - Atom hybridization
        - Aromatic systems
        
        Args:
            molecule: Molecule with bonds to analyze
            use_connectivity: If True, use connectivity patterns
        """
        # This is a placeholder for more sophisticated bond order assignment
        # A full implementation would include:
        # 1. Kekulization of aromatic systems
        # 2. Formal charge calculation
        # 3. Resonance structure consideration
        
        if not use_connectivity:
            return
        
        # Simple aromatic ring detection for 6-membered rings
        rings = self._find_rings(molecule, max_size=6)
        
        for ring in rings:
            if len(ring) == 6:
                # Check if all atoms are sp2-like (3 connections)
                all_sp2 = all(
                    molecule.atoms[atom_id].connectivity == 3
                    for atom_id in ring
                )
                
                if all_sp2:
                    # Mark bonds in ring as aromatic
                    for i in range(len(ring)):
                        atom1 = ring[i]
                        atom2 = ring[(i + 1) % len(ring)]
                        
                        bond = molecule.get_bond(atom1, atom2)
                        if bond:
                            bond.type = 'ar'
                            bond.order = 1.5
                            bond.is_aromatic = True
    
    def _find_rings(self, molecule: Molecule, max_size: int = 8) -> List[List[int]]:
        """
        Find rings in the molecular structure.
        
        Args:
            molecule: The molecule to analyze
            max_size: Maximum ring size to search for
            
        Returns:
            List of rings (each ring is a list of atom IDs)
        """
        rings = []
        
        # Simple DFS-based ring detection
        # This is a basic implementation - more sophisticated algorithms
        # like SSSR (Smallest Set of Smallest Rings) would be better
        
        visited = set()
        
        def dfs(start: int, current: int, path: List[int], depth: int):
            if depth > max_size:
                return
            
            if current == start and len(path) >= 3:
                # Found a ring
                ring = sorted(path)
                if ring not in rings:
                    rings.append(ring)
                return
            
            if current in visited and current != start:
                return
            
            visited.add(current)
            
            for neighbor in molecule.get_neighbors(current):
                if neighbor != path[-2] if len(path) > 1 else True:
                    dfs(start, neighbor, path + [neighbor], depth + 1)
            
            visited.remove(current)
        
        # Try starting from each atom
        for atom_id in molecule.atoms:
            visited.clear()
            dfs(atom_id, atom_id, [atom_id], 0)
        
        return rings
    
    def validate_bonds(self, molecule: Molecule) -> List[str]:
        """
        Validate the bonding in a molecule.
        
        Args:
            molecule: Molecule to validate
            
        Returns:
            List of validation warnings/errors
        """
        warnings = []
        
        # Check valence for each atom
        for atom in molecule.atoms.values():
            expected_valence = self._get_expected_valence(atom)
            actual_valence = self._calculate_valence(atom, molecule)
            
            if expected_valence > 0 and abs(actual_valence - expected_valence) > 0.5:
                warnings.append(
                    f"Atom {atom.id} ({atom.name}, {atom.element}) has unusual "
                    f"valence: {actual_valence:.1f} (expected ~{expected_valence})"
                )
        
        # Check for unreasonably long bonds
        for bond in molecule.bonds:
            atom1 = molecule.atoms[bond.atom1]
            atom2 = molecule.atoms[bond.atom2]
            distance = atom1.distance_to(atom2)
            
            if distance > 2.5 and not any(a.element in ['I', 'Br'] for a in [atom1, atom2]):
                warnings.append(
                    f"Unusually long bond between atoms {atom1.id} and {atom2.id}: "
                    f"{distance:.2f} Å"
                )
        
        return warnings
    
    def _get_expected_valence(self, atom: Atom) -> int:
        """Get expected valence for an atom based on its element."""
        valences = {
            'H': 1, 'C': 4, 'N': 3, 'O': 2, 'F': 1,
            'Si': 4, 'P': 3, 'S': 2, 'Cl': 1, 'Br': 1, 'I': 1
        }
        return valences.get(atom.element, -1)
    
    def _calculate_valence(self, atom: Atom, molecule: Molecule) -> float:
        """Calculate actual valence for an atom."""
        valence = 0.0
        
        for bond in molecule.bonds:
            if bond.atom1 == atom.id or bond.atom2 == atom.id:
                valence += bond.order
        
        return valence
