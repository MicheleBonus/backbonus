# backbonus/core/molecule.py
"""
Molecular data structures for BackBonus.

This module provides the core data structures for representing molecules,
atoms, and bonds with support for multiple atom type systems.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
import numpy as np
from enum import Enum


class AtomTypeSystem(Enum):
    """Supported atom type systems."""
    SYBYL = "sybyl"
    AMBER = "amber"
    GAFF = "gaff"
    GAFF2 = "gaff2"
    UNKNOWN = "unknown"


@dataclass
class Atom:
    """
    Represents an atom in a molecular structure.
    
    Attributes:
        id: Unique atom identifier
        name: Atom name (e.g., 'C1', 'N2')
        coords: 3D coordinates as numpy array
        type: Atom type string
        element: Element symbol
        type_system: The atom type system being used
        subst_id: Substituent/residue ID
        subst_name: Substituent/residue name
        charge: Partial charge
        connectivity: Number of bonds to this atom
    """
    id: int
    name: str
    coords: np.ndarray
    type: str
    element: str = ""
    type_system: AtomTypeSystem = AtomTypeSystem.UNKNOWN
    subst_id: int = 1
    subst_name: str = "UNK"
    charge: float = 0.0
    connectivity: int = 0
   
    def __post_init__(self):
        """Extract element from atom type if not provided."""
        if not self.element:
            # Get the base type without modifiers
            base_type = self.type.split('.')[0]
            
            # Handle lowercase GAFF types first
            if base_type in ['ca', 'cb', 'cc', 'cd', 'ce', 'cf', 'cg', 'ch',
                            'ci', 'cj', 'ck', 'cm', 'cn', 'cp', 'cq', 'cr',
                            'cs', 'ct', 'cu', 'cv', 'cw', 'cx', 'cy', 'cz',
                            'c', 'c1', 'c2', 'c3', 'c4', 'c5', 'c6']:
                self.element = 'C'
            elif base_type in ['na', 'nb', 'nc', 'nd', 'ne', 'nf', 'ng', 'nh',
                              'ni', 'nj', 'nk', 'nl', 'nm', 'nn', 'no', 'np',
                              'nq', 'nr', 'ns', 'nt', 'nu', 'nv', 'nw', 'nx',
                              'ny', 'nz', 'n', 'n1', 'n2', 'n3', 'n4']:
                self.element = 'N'
            elif base_type in ['o', 'oh', 'os', 'ow', 'op', 'oq']:
                self.element = 'O'
            elif base_type in ['s', 's2', 's4', 's6', 'sh', 'ss', 'sp', 'sq', 'sx', 'sy']:
                self.element = 'S'
            elif base_type in ['p', 'p2', 'p3', 'p4', 'p5', 'pb', 'pc', 'pd', 'pe', 'pf', 'px', 'py']:
                self.element = 'P'
            elif base_type in ['ha', 'hc', 'hn', 'ho', 'hp', 'hs', 'hw', 'hx',
                              'h', 'h1', 'h2', 'h3', 'h4', 'h5']:
                self.element = 'H'
            elif base_type in ['f']:
                self.element = 'F'
            elif base_type in ['cl']:
                self.element = 'Cl'
            elif base_type in ['br']:
                self.element = 'Br'
            elif base_type in ['i']:
                self.element = 'I'
            # Handle uppercase AMBER/SYBYL types
            else:
                self.element = base_type.upper()
                # Handle special cases
                if self.element in ['CA', 'CB', 'CC', 'CD', 'CE', 'CF', 'CG', 'CH',
                                   'CI', 'CJ', 'CK', 'CM', 'CN', 'CP', 'CQ', 'CR',
                                   'CS', 'CT', 'CU', 'CV', 'CW', 'CX', 'CY', 'CZ']:
                    self.element = 'C'
                elif self.element in ['NA', 'NB', 'NC', 'ND', 'NE', 'NF', 'NG', 'NH',
                                     'NI', 'NJ', 'NK', 'NL', 'NM', 'NN', 'NO', 'NP',
                                     'NQ', 'NR', 'NS', 'NT', 'NU', 'NV', 'NW', 'NX',
                                     'NY', 'NZ']:
                    self.element = 'N'
                elif self.element in ['OA', 'OB', 'OC', 'OD', 'OE', 'OF', 'OG', 'OH',
                                     'OI', 'OJ', 'OK', 'OL', 'OM', 'ON', 'OO', 'OP',
                                     'OQ', 'OR', 'OS', 'OT', 'OU', 'OV', 'OW', 'OX',
                                     'OY', 'OZ']:
                    self.element = 'O'
                elif self.element.startswith('CL'):
                    self.element = 'Cl'
                elif self.element.startswith('BR'):
                    self.element = 'Br'
 
    def distance_to(self, other: 'Atom') -> float:
        """Calculate distance to another atom."""
        return np.linalg.norm(self.coords - other.coords)


@dataclass
class Bond:
    """
    Represents a bond between atoms.
    
    Attributes:
        id: Unique bond identifier
        atom1: ID of first atom
        atom2: ID of second atom
        type: Bond type string (e.g., '1', '2', 'ar', 'am')
        order: Numeric bond order
        is_aromatic: Whether bond is aromatic
        is_amide: Whether bond is amide
    """
    id: int
    atom1: int
    atom2: int
    type: str
    order: float = 1.0
    is_aromatic: bool = False
    is_amide: bool = False
    
    def __post_init__(self):
        """Set bond properties based on type."""
        bond_orders = {
            '1': 1.0, 'S': 1.0, 'SINGLE': 1.0, 's': 1.0,
            '2': 2.0, 'D': 2.0, 'DOUBLE': 2.0, 'd': 2.0,
            '3': 3.0, 'T': 3.0, 'TRIPLE': 3.0, 't': 3.0,
            'ar': 1.5, 'AR': 1.5, 'AROMATIC': 1.5,
            'am': 1.0, 'AM': 1.0, 'AMIDE': 1.0,
            'du': 0.0, 'DU': 0.0, 'DUMMY': 0.0,
            'un': 1.0, 'UN': 1.0, 'UNKNOWN': 1.0,
            'nc': 0.0, 'NC': 0.0  # No connection
        }
        
        self.order = bond_orders.get(self.type.lower(), 1.0)
        self.is_aromatic = self.type.lower() in ['ar', 'aromatic']
        self.is_amide = self.type.lower() in ['am', 'amide']


@dataclass
class Molecule:
    """
    Represents a complete molecular structure.
    
    Attributes:
        name: Molecule name
        atoms: Dictionary of atoms indexed by ID
        bonds: List of bonds
        type_system: The atom type system used
        properties: Additional molecular properties
    """
    name: str
    atoms: Dict[int, Atom] = field(default_factory=dict)
    bonds: List[Bond] = field(default_factory=list)
    type_system: AtomTypeSystem = AtomTypeSystem.UNKNOWN
    properties: Dict[str, any] = field(default_factory=dict)
    
    @property
    def atom_count(self) -> int:
        """Number of atoms in the molecule."""
        return len(self.atoms)
    
    @property
    def bond_count(self) -> int:
        """Number of bonds in the molecule."""
        return len(self.bonds)
    
    def get_neighbors(self, atom_id: int) -> List[int]:
        """Get neighboring atom IDs for a given atom."""
        neighbors = []
        for bond in self.bonds:
            if bond.atom1 == atom_id:
                neighbors.append(bond.atom2)
            elif bond.atom2 == atom_id:
                neighbors.append(bond.atom1)
        return neighbors
    
    def get_bond(self, atom1_id: int, atom2_id: int) -> Optional[Bond]:
        """Get bond between two atoms if it exists."""
        for bond in self.bonds:
            if (bond.atom1 == atom1_id and bond.atom2 == atom2_id) or \
               (bond.atom1 == atom2_id and bond.atom2 == atom1_id):
                return bond
        return None
    
    def get_connectivity_string(self) -> str:
        """
        Generate a string representation of molecular connectivity.
        Useful for comparing molecular structures.
        """
        conn_list = []
        for atom_id, atom in sorted(self.atoms.items()):
            neighbors = []
            for neighbor_id in self.get_neighbors(atom_id):
                neighbor = self.atoms[neighbor_id]
                bond = self.get_bond(atom_id, neighbor_id)
                neighbors.append(f"{neighbor.element}({bond.order})")
            conn_list.append(f"{atom.element}[{','.join(sorted(neighbors))}]")
        return ";".join(conn_list)
    
    def calculate_connectivity(self):
        """Calculate and update connectivity for all atoms."""
        # Reset connectivity
        for atom in self.atoms.values():
            atom.connectivity = 0
        
        # Count bonds for each atom
        for bond in self.bonds:
            if bond.atom1 in self.atoms:
                self.atoms[bond.atom1].connectivity += 1
            if bond.atom2 in self.atoms:
                self.atoms[bond.atom2].connectivity += 1
    
    def get_molecular_formula(self) -> str:
        """Get molecular formula (e.g., C6H12O6)."""
        element_counts = {}
        for atom in self.atoms.values():
            element = atom.element
            element_counts[element] = element_counts.get(element, 0) + 1
        
        # Sort elements: C first, then H, then alphabetically
        formula_parts = []
        if 'C' in element_counts:
            count = element_counts.pop('C')
            formula_parts.append(f"C{count}" if count > 1 else "C")
        if 'H' in element_counts:
            count = element_counts.pop('H')
            formula_parts.append(f"H{count}" if count > 1 else "H")
        
        for element in sorted(element_counts.keys()):
            count = element_counts[element]
            formula_parts.append(f"{element}{count}" if count > 1 else element)
        
        return "".join(formula_parts)
    
    def copy(self) -> 'Molecule':
        """Create a deep copy of the molecule."""
        new_mol = Molecule(
            name=self.name,
            type_system=self.type_system,
            properties=self.properties.copy()
        )
        
        # Copy atoms
        for atom_id, atom in self.atoms.items():
            new_atom = Atom(
                id=atom.id,
                name=atom.name,
                coords=atom.coords.copy(),
                type=atom.type,
                element=atom.element,
                type_system=atom.type_system,
                subst_id=atom.subst_id,
                subst_name=atom.subst_name,
                charge=atom.charge,
                connectivity=atom.connectivity
            )
            new_mol.atoms[atom_id] = new_atom
        
        # Copy bonds
        for bond in self.bonds:
            new_bond = Bond(
                id=bond.id,
                atom1=bond.atom1,
                atom2=bond.atom2,
                type=bond.type,
                order=bond.order,
                is_aromatic=bond.is_aromatic,
                is_amide=bond.is_amide
            )
            new_mol.bonds.append(new_bond)
        
        return new_mol
