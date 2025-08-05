# backbonus/atom_types/mapper.py
"""
Atom type mapping and conversion system.

This module provides functionality to map between different atom type systems
(SYBYL, AMBER, GAFF, GAFF2) using correspondence tables derived from Antechamber.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
import logging

# Assume Atom, AtomTypeSystem are defined in a core module.
# Creating placeholder classes to make this file self-contained for testing.
class AtomTypeSystem:
    SYBYL = "sybyl"
    AMBER = "amber"
    GAFF = "gaff"
    GAFF2 = "gaff2"
    UNKNOWN = "unknown"

@dataclass
class Atom:
    type: str
    element: str
    connectivity: int

@dataclass
class AtomTypeDefinition:
    """Definition of an atom type with its properties."""
    type_name: str
    atomic_num: int
    connectivity: int  # Number of attached atoms
    element: str
    description: str = ""
    equivalent_types: List[str] = None
    
    def __post_init__(self):
        if self.equivalent_types is None:
            self.equivalent_types = []


class AtomTypeMapper:
    """
    Maps atom types between different type systems.
    
    This class loads and manages atom type correspondence data from
    Antechamber-style definition files, allowing conversion between
    SYBYL, AMBER, GAFF, and GAFF2 atom type systems.
    """
    
    def __init__(self, data_dir: Optional[Path] = None):
        """
        Initialize the atom type mapper.
        
        Args:
            data_dir: Directory containing atom type definition files.
                     If None, uses the default data directory.
        """
        self.logger = logging.getLogger(__name__)
        
        if data_dir is None:
            data_dir = Path(__file__).parent / "data"
        
        self.data_dir = Path(data_dir)
        self.type_definitions = {
            AtomTypeSystem.SYBYL: {}, 
            AtomTypeSystem.AMBER: {}, 
            AtomTypeSystem.GAFF: {}, 
            AtomTypeSystem.GAFF2: {}
        }
        self.type_mappings = {}
        self.element_connectivity_map = {}
        
        self._load_all_data()
    
    def _load_all_data(self):
        """Load all atom type data from definition files."""
        # Load type definitions first
        type_files = {
            AtomTypeSystem.SYBYL: "ATOMTYPE_SYBYL.DEF",
            AtomTypeSystem.AMBER: "ATOMTYPE_AMBER.DEF",
            AtomTypeSystem.GAFF: "ATOMTYPE_GFF.DEF",
            AtomTypeSystem.GAFF2: "ATOMTYPE_GFF2.DEF"
        }
        
        for system, filename in type_files.items():
            filepath = self.data_dir / filename
            if filepath.exists():
                self._load_atomtype_def(filepath, system)
                self.logger.info(f"Loaded {len(self.type_definitions[system])} types for {system}")
            else:
                self.logger.warning(f"Definition file not found: {filepath}")
        
        # Then load mappings and correspondence
        self._load_atomtype_check()
        self._load_corr_name_type()
        
        # Log summary
        total_mappings = sum(len(v) for v in self.type_mappings.values())
        self.logger.info(f"Total mappings loaded: {total_mappings}")
    
    def _load_atomtype_check(self):
        """Load atom type correspondence from ATOMTYPE_CHECK.TAB."""
        filepath = self.data_dir / "ATOMTYPE_CHECK.TAB"
        if not filepath.exists():
            self.logger.warning(f"ATOMTYPE_CHECK.TAB not found at {filepath}")
            return

        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                parts = line.split()
                if len(parts) >= 2:
                    source_type = parts[0]
                    sybyl_type = parts[1]
                    
                    # Determine source system based on case and known patterns
                    # AMBER uses uppercase, GAFF/GAFF2 use lowercase
                    if source_type[0].isupper():
                        # Special AMBER types that start with numbers
                        if source_type in ['2C', '3C', 'C0', 'C8']:
                            source_system = AtomTypeSystem.AMBER
                        # Regular uppercase types
                        elif source_type.upper() == source_type:
                            source_system = AtomTypeSystem.AMBER
                        else:
                            continue  # Skip mixed case
                    else:
                        # Lowercase types are GAFF/GAFF2
                        # Check if type exists in GAFF or GAFF2 definitions
                        if source_type in self.type_definitions[AtomTypeSystem.GAFF]:
                            self._add_mapping(AtomTypeSystem.GAFF, source_type, 
                                            AtomTypeSystem.SYBYL, sybyl_type)
                        if source_type in self.type_definitions[AtomTypeSystem.GAFF2]:
                            self._add_mapping(AtomTypeSystem.GAFF2, source_type, 
                                            AtomTypeSystem.SYBYL, sybyl_type)
                        continue
                    
                    # Add AMBER mapping
                    if source_system == AtomTypeSystem.AMBER:
                        self._add_mapping(AtomTypeSystem.AMBER, source_type, 
                                        AtomTypeSystem.SYBYL, sybyl_type)
    
    def _load_corr_name_type(self):
        """Load atom type properties from CORR_NAME_TYPE.DAT."""
        filepath = self.data_dir / "CORR_NAME_TYPE.DAT"
        if not filepath.exists():
            self.logger.warning(f"CORR_NAME_TYPE.DAT not found at {filepath}")
            return
        
        with open(filepath, 'r') as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                parts = line.split()
                if len(parts) >= 3:
                    sybyl_type = parts[0]
                    element = parts[1]
                    conn_str = parts[2]
                    
                    # Handle connectivity values
                    if conn_str == '-1':
                        connectivity = -1  # Variable connectivity
                    elif conn_str.startswith('('):
                        # Handle ranges like (2,3,4,5) or descriptions like (1 or 2)
                        connectivity = -1
                    else:
                        try:
                            connectivity = int(conn_str)
                        except ValueError:
                            connectivity = -1
                    
                    if element not in self.element_connectivity_map:
                        self.element_connectivity_map[element] = {}
                    self.element_connectivity_map[element][sybyl_type] = connectivity
    
    def _load_atomtype_def(self, filepath: Path, system: AtomTypeSystem):
        """
        Load atom type definitions from a .DEF file.
        """
        with open(filepath, 'r') as f:
            last_atd_name = None  # To correctly handle EQUA lines

            for line in f:
                line = line.strip()
                if not line or line.startswith('#') or line.startswith('//'):
                    continue
                
                # Handle line continuations marked with &
                if line.endswith('&'):
                    line = line[:-1].strip()
                
                parts = line.split()
                if not parts:
                    continue

                if parts[0] == 'ATD':
                    if len(parts) < 5:  # Need at least ATD, name, res, atomic_num, connectivity
                        continue

                    type_name = parts[1]
                    
                    # Parse atomic number (f4) - handle wildcards
                    if len(parts) > 3 and parts[3] != '*':
                        try:
                            atomic_num = int(parts[3])
                        except ValueError:
                            atomic_num = 0
                    else:
                        atomic_num = 0
                    
                    # Parse connectivity (f5) - handle wildcards
                    if len(parts) > 4 and parts[4] != '*':
                        try:
                            connectivity = int(parts[4])
                        except ValueError:
                            connectivity = -1
                    else:
                        connectivity = -1

                    element = self._atomic_num_to_element(atomic_num)
                    
                    # Extract description if present (in parentheses)
                    description = ""
                    full_line = ' '.join(parts[5:]) if len(parts) > 5 else ""
                    match = re.search(r'\((.*?)\)', full_line)
                    if match:
                        description = match.group(1)
                    
                    definition = AtomTypeDefinition(
                        type_name=type_name,
                        atomic_num=atomic_num,
                        connectivity=connectivity,
                        element=element,
                        description=description
                    )
                    
                    self.type_definitions[system][type_name] = definition
                    last_atd_name = type_name

                elif parts[0] == 'EQUA':
                    # Handle equivalent types
                    if len(parts) >= 2 and last_atd_name:
                        equiv_type = parts[1]
                        if last_atd_name in self.type_definitions[system]:
                            self.type_definitions[system][last_atd_name].equivalent_types.append(equiv_type)

    def _add_mapping(self, system1: AtomTypeSystem, type1: str,
                    system2: AtomTypeSystem, type2: str):
        """Add a bidirectional mapping between two atom types."""
        key1 = (system1, system2)
        key2 = (system2, system1)
        
        if key1 not in self.type_mappings:
            self.type_mappings[key1] = {}
        if key2 not in self.type_mappings:
            self.type_mappings[key2] = {}
        
        self.type_mappings[key1][type1] = type2
        self.type_mappings[key2][type2] = type1
        
        self.logger.debug(f"Added mapping: {system1}:{type1} <-> {system2}:{type2}")
    
    def _atomic_num_to_element(self, atomic_num: int) -> str:
        """Convert atomic number to element symbol."""
        element_map = {
            0: 'LP', 1: 'H', 2: 'He', 3: 'Li', 4: 'Be', 5: 'B', 6: 'C', 7: 'N', 8: 'O',
            9: 'F', 10: 'Ne', 11: 'Na', 12: 'Mg', 13: 'Al', 14: 'Si', 15: 'P',
            16: 'S', 17: 'Cl', 18: 'Ar', 19: 'K', 20: 'Ca', 21: 'Sc', 22: 'Ti', 23: 'V',
            24: 'Cr', 25: 'Mn', 26: 'Fe', 27: 'Co', 28: 'Ni', 29: 'Cu', 30: 'Zn',
            31: 'Ga', 32: 'Ge', 33: 'As', 34: 'Se', 35: 'Br', 36: 'Kr', 37: 'Rb',
            38: 'Sr', 39: 'Y', 40: 'Zr', 41: 'Nb', 42: 'Mo', 43: 'Tc', 44: 'Ru',
            45: 'Rh', 46: 'Pd', 47: 'Ag', 48: 'Cd', 49: 'In', 50: 'Sn', 51: 'Sb',
            52: 'Te', 53: 'I', 54: 'Xe', 55: 'Cs', 56: 'Ba', 57: 'La', 58: 'Ce',
            59: 'Pr', 60: 'Nd', 61: 'Pm', 62: 'Sm', 63: 'Eu', 64: 'Gd', 65: 'Tb',
            66: 'Dy', 67: 'Ho', 68: 'Er', 69: 'Tm', 70: 'Yb', 71: 'Lu', 72: 'Hf',
            73: 'Ta', 74: 'W', 75: 'Re', 76: 'Os', 77: 'Ir', 78: 'Pt', 79: 'Au',
            80: 'Hg', 81: 'Tl', 82: 'Pb', 83: 'Bi', 84: 'Po', 85: 'At', 86: 'Rn',
            87: 'Fr', 88: 'Ra', 89: 'Ac', 90: 'Th', 91: 'Pa', 92: 'U', 93: 'Np',
            94: 'Pu', 95: 'Am', 96: 'Cm', 97: 'Bk', 98: 'Cf', 99: 'Es', 100: 'Fm',
            101: 'Md', 102: 'No', 103: 'Lr', 104: 'Rf', 105: 'Db', 106: 'Sg',
            107: 'Bh', 108: 'Hs', 109: 'Mt'
        }
        return element_map.get(atomic_num, 'X')
    
    def map_type(self, atom_type: str, from_system: AtomTypeSystem,
                 to_system: AtomTypeSystem) -> Optional[str]:
        """
        Map an atom type from one system to another.
        
        Args:
            atom_type: The atom type to map
            from_system: The source atom type system
            to_system: The target atom type system
            
        Returns:
            The mapped atom type, or None if no mapping exists
        """
        if from_system == to_system:
            return atom_type
        
        # Direct mapping
        key = (from_system, to_system)
        if key in self.type_mappings and atom_type in self.type_mappings[key]:
            mapped = self.type_mappings[key][atom_type]
            self.logger.debug(f"Direct mapping: {from_system}:{atom_type} -> {to_system}:{mapped}")
            return mapped
        
        # Try equivalent types
        if from_system in self.type_definitions and atom_type in self.type_definitions[from_system]:
            definition = self.type_definitions[from_system][atom_type]
            for equiv in definition.equivalent_types:
                if key in self.type_mappings and equiv in self.type_mappings[key]:
                    mapped = self.type_mappings[key][equiv]
                    self.logger.debug(f"Equivalent mapping: {from_system}:{atom_type} -> {to_system}:{mapped} (via {equiv})")
                    return mapped
        
        # Try indirect mapping through SYBYL as intermediate
        if to_system != AtomTypeSystem.SYBYL and from_system != AtomTypeSystem.SYBYL:
            sybyl_type = self.map_type(atom_type, from_system, AtomTypeSystem.SYBYL)
            if sybyl_type:
                final_type = self.map_type(sybyl_type, AtomTypeSystem.SYBYL, to_system)
                if final_type:
                    self.logger.debug(f"Indirect mapping: {from_system}:{atom_type} -> SYBYL:{sybyl_type} -> {to_system}:{final_type}")
                    return final_type
        
        self.logger.debug(f"No mapping found for {atom_type} from {from_system} to {to_system}")
        return None

    def get_element_for_type(self, atom_type: str, system: AtomTypeSystem) -> Optional[str]:
        """Get the element symbol for a given atom type."""
        if system in self.type_definitions and atom_type in self.type_definitions[system]:
            return self.type_definitions[system][atom_type].element
        
        # Fallback: try to extract element from type name
        base_type = atom_type.split('.')[0].lower()
        
        # Handle common GAFF/GAFF2 types
        if base_type in ['ca', 'cb', 'cc', 'cd', 'ce', 'cf', 'cg', 'ch',
                        'ci', 'cj', 'ck', 'cm', 'cn', 'cp', 'cq', 'cr',
                        'cs', 'ct', 'cu', 'cv', 'cw', 'cx', 'cy', 'cz',
                        'c', 'c1', 'c2', 'c3', 'c4', 'c5', 'c6']:
            return 'C'
        elif base_type in ['na', 'nb', 'nc', 'nd', 'ne', 'nf', 'ng', 'nh',
                          'ni', 'nj', 'nk', 'nl', 'nm', 'nn', 'no', 'np',
                          'nq', 'nr', 'ns', 'nt', 'nu', 'nv', 'nw', 'nx',
                          'ny', 'nz', 'n', 'n1', 'n2', 'n3', 'n4']:
            return 'N'
        elif base_type in ['o', 'oh', 'os', 'ow', 'op', 'oq']:
            return 'O'
        elif base_type in ['s', 's2', 's4', 's6', 'sh', 'ss', 'sp', 'sq', 'sx', 'sy']:
            return 'S'
        elif base_type in ['p', 'p2', 'p3', 'p4', 'p5', 'pb', 'pc', 'pd', 'pe', 'pf', 'px', 'py']:
            return 'P'
        elif base_type in ['ha', 'hc', 'hn', 'ho', 'hp', 'hs', 'hw', 'hx',
                          'h', 'h1', 'h2', 'h3', 'h4', 'h5']:
            return 'H'
        elif base_type in ['f']:
            return 'F'
        elif base_type in ['cl']:
            return 'Cl'
        elif base_type in ['br']:
            return 'Br'
        elif base_type in ['i']:
            return 'I'
        
        # Try uppercase extraction for AMBER/SYBYL types
        upper_type = atom_type.split('.')[0].upper()
        if upper_type.startswith('CL'):
            return 'Cl'
        if upper_type.startswith('BR'):
            return 'Br'
        if upper_type in ['LP', 'DU']:
            return 'LP'
        
        # Try to extract element from first letter(s)
        match = re.match(r'^([A-Z][a-z]?)', upper_type)
        if match:
            elem = match.group(1)
            # Normalize case
            if len(elem) == 2:
                elem = elem[0] + elem[1].lower()
            return elem
            
        return None

    def get_compatible_types(self, element: str, connectivity: int,
                           system: AtomTypeSystem) -> List[str]:
        """Get atom types compatible with given element and connectivity."""
        compatible = []
        if system in self.type_definitions:
            for type_name, definition in self.type_definitions[system].items():
                if definition.element == element:
                    # -1 means variable connectivity
                    if definition.connectivity == -1 or definition.connectivity == connectivity:
                        compatible.append(type_name)
        
        self.logger.debug(f"Compatible types for {element} with connectivity {connectivity} in {system}: {compatible}")
        return compatible
    
    def detect_type_system(self, atom_types: List[str]) -> AtomTypeSystem:
        """
        Try to detect which atom type system is being used.
        
        Args:
            atom_types: List of atom types to analyze
            
        Returns:
            The detected atom type system
        """
        if not atom_types:
            return AtomTypeSystem.UNKNOWN
            
        system_scores = {system: 0 for system in self.type_definitions.keys()}
        unique_types = set(atom_types)
        
        # Count exact matches
        for atom_type in unique_types:
            for system, definitions in self.type_definitions.items():
                if atom_type in definitions:
                    system_scores[system] += 1
        
        # Check for SYBYL pattern if no exact matches
        if not any(system_scores.values()):
            sybyl_pattern = re.compile(r'^[A-Z][a-z]?\.[a-zA-Z0-9]+$')
            sybyl_matches = sum(1 for t in unique_types if sybyl_pattern.match(t))
            if sybyl_matches > 0 and sybyl_matches / len(unique_types) >= 0.5:
                self.logger.info(f"Detected SYBYL based on pattern matching ({sybyl_matches}/{len(unique_types)} matches)")
                return AtomTypeSystem.SYBYL
        
        # Return system with highest score
        sorted_scores = sorted(system_scores.items(), key=lambda item: item[1], reverse=True)
        if sorted_scores[0][1] > 0:
            best_system = sorted_scores[0][0]
            self.logger.info(f"Detected {best_system} with score {sorted_scores[0][1]}/{len(unique_types)}")
            return best_system
        
        # Additional heuristics based on case
        lowercase_count = sum(1 for t in unique_types if t.islower())
        uppercase_count = sum(1 for t in unique_types if t.isupper() or t[0].isdigit())
        
        if lowercase_count > uppercase_count:
            self.logger.info("Detected GAFF/GAFF2 based on lowercase convention")
            return AtomTypeSystem.GAFF
        elif uppercase_count > lowercase_count:
            self.logger.info("Detected AMBER based on uppercase convention")
            return AtomTypeSystem.AMBER
        
        return AtomTypeSystem.UNKNOWN
    
    def get_all_mappings(self, from_system: AtomTypeSystem, 
                        to_system: AtomTypeSystem) -> Dict[str, str]:
        """Get all available mappings between two systems."""
        key = (from_system, to_system)
        if key in self.type_mappings:
            return dict(self.type_mappings[key])
        return {}
    
    def has_type(self, atom_type: str, system: AtomTypeSystem) -> bool:
        """Check if an atom type exists in a given system."""
        return system in self.type_definitions and atom_type in self.type_definitions[system]
