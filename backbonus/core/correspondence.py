# backbonus/core/correspondence.py
"""
Enhanced atom correspondence algorithms with cross-type-system support.

This module implements graph-based correspondence finding that can work
across different atom type systems (SYBYL, AMBER, GAFF, GAFF2).
"""

import time
import logging
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass
from enum import Enum

import networkx as nx
from networkx.algorithms import isomorphism

from .molecule import Molecule, Atom, Bond, AtomTypeSystem
from .bond_detection import BondDetector
from ..atom_types.mapper import AtomTypeMapper


class MatchingStrategy(Enum):
    """Available matching strategies."""
    EXACT = "exact"              # Exact atom type match
    ELEMENT_ONLY = "element"     # Match only elements
    RELAXED = "relaxed"          # Match elements and connectivity
    CROSS_SYSTEM = "cross"       # Match across type systems
    SUBGRAPH = "subgraph"        # Partial match
    SPATIAL = "spatial"          # Spatial alignment-based


@dataclass
class CorrespondenceResult:
    """Results from correspondence determination."""
    mapping: Dict[int, int]
    strategy_used: MatchingStrategy
    confidence: float
    match_percentage: float
    unmatched_atoms: Set[int]
    execution_time: float
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []


class AtomCorrespondence:
    """
    Enhanced atom correspondence finder with cross-type-system support.
    
    This class uses graph isomorphism algorithms to find atom-wise
    correspondence between molecules, with support for matching across
    different atom type systems.
    """
    
    def __init__(self, template: Molecule, target: Molecule, 
                 type_mapper: Optional[AtomTypeMapper] = None):
        """
        Initialize correspondence finder.
        
        Args:
            template: Template molecule
            target: Target molecule to match
            type_mapper: Atom type mapper for cross-system matching
        """
        self.template = template
        self.target = target
        self.type_mapper = type_mapper or AtomTypeMapper()
        self.logger = logging.getLogger(__name__)
        
        # Build molecular graphs
        self.template_graph = self._build_graph(template)
        self.target_graph = self._build_graph(target)
        
        # Detect type systems if not set
        self._detect_type_systems()
    
    def _detect_type_systems(self):
        """Detect atom type systems if not already set."""
        if self.template.type_system == AtomTypeSystem.UNKNOWN:
            template_types = [atom.type for atom in self.template.atoms.values()]
            self.template.type_system = self.type_mapper.detect_type_system(template_types)
            self.logger.info(f"Detected template type system: {self.template.type_system}")
        
        if self.target.type_system == AtomTypeSystem.UNKNOWN:
            target_types = [atom.type for atom in self.target.atoms.values()]
            self.target.type_system = self.type_mapper.detect_type_system(target_types)
            self.logger.info(f"Detected target type system: {self.target.type_system}")
    
    def _build_graph(self, molecule: Molecule) -> nx.Graph:
        """Build NetworkX graph from molecule."""
        G = nx.Graph()
        
        # Add nodes with all atom properties
        for atom_id, atom in molecule.atoms.items():
            G.add_node(atom_id, atom=atom)
        
        # Add edges with bond properties
        for bond in molecule.bonds:
            G.add_edge(bond.atom1, bond.atom2, bond=bond)
        
        return G
    
    def find_correspondence(self, strategies: Optional[List[MatchingStrategy]] = None,
                          timeout: float = 30.0) -> CorrespondenceResult:
        """
        Find atom correspondence using multiple strategies.
        
        Args:
            strategies: List of strategies to try (default: all)
            timeout: Maximum time to spend searching
            
        Returns:
            Best correspondence result found
        """
        start_time = time.time()
        
        if strategies is None:
            # Default strategy order based on type systems
            if self.template.type_system == self.target.type_system:
                strategies = [
                    MatchingStrategy.EXACT,
                    MatchingStrategy.RELAXED,
                    MatchingStrategy.ELEMENT_ONLY,
                    MatchingStrategy.SUBGRAPH
                ]
            else:
                strategies = [
                    MatchingStrategy.CROSS_SYSTEM,
                    MatchingStrategy.RELAXED,
                    MatchingStrategy.ELEMENT_ONLY,
                    MatchingStrategy.SUBGRAPH
                ]
        
        best_result = None
        
        for strategy in strategies:
            if time.time() - start_time > timeout:
                self.logger.warning(f"Timeout reached after {timeout}s")
                break
            
            self.logger.info(f"Trying {strategy.value} matching...")
            
            if strategy == MatchingStrategy.EXACT:
                result = self._try_exact_match()
            elif strategy == MatchingStrategy.ELEMENT_ONLY:
                result = self._try_element_match()
            elif strategy == MatchingStrategy.RELAXED:
                result = self._try_relaxed_match()
            elif strategy == MatchingStrategy.CROSS_SYSTEM:
                result = self._try_cross_system_match()
            elif strategy == MatchingStrategy.SUBGRAPH:
                result = self._try_subgraph_match()
            elif strategy == MatchingStrategy.SPATIAL:
                result = self._try_spatial_match()
            else:
                continue
            
            if result:
                execution_time = time.time() - start_time
                correspondence = self._create_result(result, strategy, execution_time)
                
                # Keep best result based on confidence
                if not best_result or correspondence.confidence > best_result.confidence:
                    best_result = correspondence
                
                # If we have a perfect match, stop searching
                if correspondence.match_percentage == 100.0:
                    break
        
        # Return best result or empty result
        if best_result:
            return best_result
        else:
            return CorrespondenceResult(
                mapping={},
                strategy_used=MatchingStrategy.EXACT,
                confidence=0.0,
                match_percentage=0.0,
                unmatched_atoms=set(self.target.atoms.keys()),
                execution_time=time.time() - start_time,
                warnings=["No correspondence found"]
            )
    
    def _try_exact_match(self) -> Optional[Dict[int, int]]:
        """Try exact matching including atom types and bond orders."""
        def node_match(n1, n2):
            atom1 = n1['atom']
            atom2 = n2['atom']
            return (atom1.element == atom2.element and
                   atom1.type == atom2.type)
        
        def edge_match(e1, e2):
            bond1 = e1.get('bond')
            bond2 = e2.get('bond')
            if bond1 and bond2:
                return bond1.order == bond2.order
            return True
        
        GM = isomorphism.GraphMatcher(
            self.target_graph,
            self.template_graph,
            node_match=node_match,
            edge_match=edge_match
        )
        
        if GM.is_isomorphic():
            return next(GM.isomorphisms_iter())
        return None
    
    def _try_element_match(self) -> Optional[Dict[int, int]]:
        """Try matching based only on elements."""
        def node_match(n1, n2):
            return n1['atom'].element == n2['atom'].element
        
        GM = isomorphism.GraphMatcher(
            self.target_graph,
            self.template_graph,
            node_match=node_match
        )
        
        if GM.is_isomorphic():
            return next(GM.isomorphisms_iter())
        return None
    
    def _try_relaxed_match(self) -> Optional[Dict[int, int]]:
        """Try matching based on elements and connectivity."""
        def node_match(n1, n2):
            atom1 = n1['atom']
            atom2 = n2['atom']
            return (atom1.element == atom2.element and
                   atom1.connectivity == atom2.connectivity)
        
        GM = isomorphism.GraphMatcher(
            self.target_graph,
            self.template_graph,
            node_match=node_match
        )
        
        if GM.is_isomorphic():
            return next(GM.isomorphisms_iter())
        return None
    
    def _try_cross_system_match(self) -> Optional[Dict[int, int]]:
        """Try matching across different atom type systems."""
        if not self.type_mapper:
            return None
        
        def node_match(n1, n2):
            atom1 = n1['atom']  # target atom
            atom2 = n2['atom']  # template atom
            
            # First check element match
            if atom1.element != atom2.element:
                return False
            
            # Map target atom type to template system
            mapped_target_type = self.type_mapper.map_type(
                atom1.type, self.target.type_system, self.template.type_system
            )
            
            if mapped_target_type == atom2.type:
                return True
            
            # Also try mapping template type to target system
            mapped_template_type = self.type_mapper.map_type(
                atom2.type, self.template.type_system, self.target.type_system
            )
            
            return mapped_template_type == atom1.type

        GM = isomorphism.GraphMatcher(
            self.target_graph,
            self.template_graph,
            node_match=node_match
        )
        
        if GM.is_isomorphic():
            return next(GM.isomorphisms_iter())
        return None
    
    def _try_subgraph_match(self) -> Optional[Dict[int, int]]:
        """Try subgraph isomorphism for partial matches."""
        def node_match(n1, n2):
            return n1['atom'].element == n2['atom'].element
        
        GM = isomorphism.GraphMatcher(
            self.target_graph,
            self.template_graph,
            node_match=node_match
        )
        
        if GM.subgraph_is_isomorphic():
            # Get the largest subgraph match
            best_match = {}
            for match in GM.subgraph_isomorphisms_iter():
                if len(match) > len(best_match):
                    best_match = match
            return best_match if best_match else None
        return None
    
    def _try_spatial_match(self) -> Optional[Dict[int, int]]:
        """Try matching based on spatial alignment (placeholder)."""
        # This would implement RMSD-based alignment
        # For now, return None
        return None
    
    def _create_result(self, mapping: Dict[int, int], 
                      strategy: MatchingStrategy,
                      execution_time: float) -> CorrespondenceResult:
        """Create a detailed correspondence result."""
        matched_atoms = set(mapping.keys())
        all_atoms = set(self.target.atoms.keys())
        unmatched_atoms = all_atoms - matched_atoms
        
        match_percentage = (len(matched_atoms) / len(all_atoms)) * 100 if all_atoms else 0
        
        # Calculate confidence
        confidence = self._calculate_confidence(mapping, strategy)
        
        # Generate warnings
        warnings = []
        if unmatched_atoms:
            warnings.append(f"{len(unmatched_atoms)} atoms unmatched")
        
        if self.template.type_system != self.target.type_system:
            warnings.append(
                f"Different type systems: {self.template.type_system.value} "
                f"vs {self.target.type_system.value}"
            )
        
        return CorrespondenceResult(
            mapping=mapping,
            strategy_used=strategy,
            confidence=confidence,
            match_percentage=match_percentage,
            unmatched_atoms=unmatched_atoms,
            execution_time=execution_time,
            warnings=warnings
        )
    
    def _calculate_confidence(self, mapping: Dict[int, int],
                            strategy: MatchingStrategy) -> float:
        """Calculate confidence score for the correspondence."""
        # Base confidence by strategy
        base_confidence = {
            MatchingStrategy.EXACT: 1.0,
            MatchingStrategy.CROSS_SYSTEM: 0.9,
            MatchingStrategy.RELAXED: 0.8,
            MatchingStrategy.ELEMENT_ONLY: 0.6,
            MatchingStrategy.SUBGRAPH: 0.5,
            MatchingStrategy.SPATIAL: 0.7
        }
        
        confidence = base_confidence.get(strategy, 0.5)
        
        # Adjust based on match completeness
        match_ratio = len(mapping) / len(self.target.atoms)
        confidence *= match_ratio
        
        # Additional checks for high confidence
        if strategy in [MatchingStrategy.EXACT, MatchingStrategy.CROSS_SYSTEM]:
            # Check if molecular formulas match
            if self.template.get_molecular_formula() == self.target.get_molecular_formula():
                confidence = min(confidence * 1.1, 1.0)
        
        return confidence
