# backbonus/core/writer.py
"""
Mol2 file writer with format preservation.
"""

from pathlib import Path
from typing import Optional
import logging

from .molecule import Molecule


class Mol2Writer:
    """Write molecular structures to mol2 format."""
    
    def __init__(self, molecule: Molecule, filepath: Path):
        """
        Initialize writer.
        
        Args:
            molecule: Molecule to write
            filepath: Output file path
        """
        self.molecule = molecule
        self.filepath = Path(filepath)
        self.logger = logging.getLogger(__name__)
    
    def write(self, include_charges: bool = True,
              include_substructure: bool = True):
        """
        Write molecule to mol2 file.
        
        Args:
            include_charges: Include partial charges
            include_substructure: Include substructure section
        """
        with open(self.filepath, 'w') as f:
            # Write MOLECULE section
            f.write("@<TRIPOS>MOLECULE\n")
            f.write(f"{self.molecule.name}\n")
            f.write(f"{self.molecule.atom_count} {self.molecule.bond_count} ")
            f.write(f"{len(set(a.subst_id for a in self.molecule.atoms.values()))} 0 0\n")
            f.write("SMALL\n")
            
            # Determine charge type
            if include_charges and any(a.charge != 0 for a in self.molecule.atoms.values()):
                f.write("USER_CHARGES\n")
            else:
                f.write("NO_CHARGES\n")
            f.write("\n")
            
            # Write ATOM section
            f.write("@<TRIPOS>ATOM\n")
            for atom_id in sorted(self.molecule.atoms.keys()):
                atom = self.molecule.atoms[atom_id]
                
                # Format atom line
                line = f"{atom.id:>7d} {atom.name:<8s} "
                line += f"{atom.coords[0]:>10.4f} {atom.coords[1]:>10.4f} {atom.coords[2]:>10.4f} "
                line += f"{atom.type:<8s} {atom.subst_id:>3d} {atom.subst_name:<8s}"
                
                if include_charges:
                    line += f" {atom.charge:>8.4f}"
                
                f.write(line + "\n")
            
            # Write BOND section
            if self.molecule.bonds:
                f.write("@<TRIPOS>BOND\n")
                for bond in self.molecule.bonds:
                    f.write(
                        f"{bond.id:>7d} {bond.atom1:>7d} {bond.atom2:>7d} "
                        f"{bond.type:>4s}\n"
                    )
            
            # Write SUBSTRUCTURE section if requested
            if include_substructure:
                substruct_info = self.molecule.properties.get('substructure_info')
                if substruct_info:
                    f.write("@<TRIPOS>SUBSTRUCTURE\n")
                    f.write(substruct_info)
                    if not substruct_info.endswith('\n'):
                        f.write('\n')
                else:
                    # Generate basic substructure info
                    subst_ids = sorted(set(a.subst_id for a in self.molecule.atoms.values()))
                    f.write("@<TRIPOS>SUBSTRUCTURE\n")
                    for subst_id in subst_ids:
                        # Find atoms in this substructure
                        subst_atoms = [
                            a for a in self.molecule.atoms.values() 
                            if a.subst_id == subst_id
                        ]
                        if subst_atoms:
                            subst_name = subst_atoms[0].subst_name
                            first_atom = min(a.id for a in subst_atoms)
                            f.write(
                                f"{subst_id:>7d} {subst_name:<8s} {first_atom:>7d} "
                                f"RESIDUE           1 A     {subst_name:<4s}\n"
                            )
        
        self.logger.info(f"Written mol2 file: {self.filepath}")
