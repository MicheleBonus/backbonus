#!/usr/bin/env python3
"""
Basic usage example for BackBonus.

This script demonstrates how to:
1. Load mol2 files
2. Find atom correspondence
3. Rename atoms based on correspondence
4. Save results
"""

from pathlib import Path
import logging

from backbonus import (
    Mol2Parser, AtomCorrespondence, Mol2Writer,
    AtomTypeMapper, MatchingStrategy
)


def main():
    """Run basic BackBonus example."""
    
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(levelname)s: %(message)s'
    )
    
    # Define input files
    template_file = Path("sample_molecules/template_sybyl.mol2")
    target_file = Path("sample_molecules/target_gaff2.mol2")
    
    # Check if files exist
    if not template_file.exists():
        print(f"Error: Template file not found: {template_file}")
        return
    if not target_file.exists():
        print(f"Error: Target file not found: {target_file}")
        return
    
    print("BackBonus Basic Usage Example")
    print("=" * 50)
    
    # Initialize atom type mapper
    print("\n1. Initializing atom type mapper...")
    type_mapper = AtomTypeMapper()
    print("   ✓ Type mapper initialized")
    
    # Parse template molecule
    print(f"\n2. Parsing template: {template_file.name}")
    template_parser = Mol2Parser(
        template_file,
        detect_bonds=True,  # Auto-detect bonds if missing
        validate=True       # Validate molecular structure
    )
    template = template_parser.parse()
    print(f"   ✓ Loaded: {template.name}")
    print(f"   ✓ Atoms: {template.atom_count}")
    print(f"   ✓ Bonds: {template.bond_count}")
    print(f"   ✓ Type system: {template.type_system.value}")
    
    # Parse target molecule
    print(f"\n3. Parsing target: {target_file.name}")
    target_parser = Mol2Parser(
        target_file,
        detect_bonds=True,
        validate=True
    )
    target = target_parser.parse()
    print(f"   ✓ Loaded: {target.name}")
    print(f"   ✓ Atoms: {target.atom_count}")
    print(f"   ✓ Bonds: {target.bond_count}")
    print(f"   ✓ Type system: {target.type_system.value}")
    
    # Find correspondence
    print("\n4. Finding atom correspondence...")
    correspondence = AtomCorrespondence(template, target, type_mapper)
    
    # Define strategies to try
    strategies = [
        MatchingStrategy.CROSS_SYSTEM,  # For different type systems
        MatchingStrategy.EXACT,         # For same type systems
        MatchingStrategy.RELAXED,       # Element + connectivity
        MatchingStrategy.ELEMENT_ONLY   # Last resort
    ]
    
    result = correspondence.find_correspondence(
        strategies=strategies,
        timeout=30.0
    )
    
    # Display results
    print("\n5. Results:")
    print(f"   ✓ Strategy used: {result.strategy_used.value}")
    print(f"   ✓ Matched atoms: {len(result.mapping)}/{target.atom_count}")
    print(f"   ✓ Match percentage: {result.match_percentage:.1f}%")
    print(f"   ✓ Confidence: {result.confidence:.2f}")
    print(f"   ✓ Time: {result.execution_time:.3f}s")
    
    # Show warnings if any
    if result.warnings:
        print("\n   ⚠ Warnings:")
        for warning in result.warnings:
            print(f"     - {warning}")
    
    # Show sample correspondences
    if result.mapping:
        print("\n6. Sample atom correspondences:")
        print("   Target → Template")
        for i, (target_id, template_id) in enumerate(result.mapping.items()):
            if i >= 5:  # Show only first 5
                print("   ...")
                break
            
            target_atom = target.atoms[target_id]
            template_atom = template.atoms[template_id]
            
            print(f"   {target_id:3d}: {target_atom.name:4s} ({target_atom.type:4s}) → "
                  f"{template_id:3d}: {template_atom.name:4s} ({template_atom.type:4s})")
    
    # Rename atoms if good correspondence found
    if result.match_percentage >= 80:
        print("\n7. Renaming atoms based on correspondence...")
        
        # Create a copy of the target molecule
        renamed_mol = target.copy()
        
        # Rename atoms
        rename_count = 0
        for target_id, template_id in result.mapping.items():
            old_name = renamed_mol.atoms[target_id].name
            new_name = template.atoms[template_id].name
            renamed_mol.atoms[target_id].name = new_name
            rename_count += 1
        
        print(f"   ✓ Renamed {rename_count} atoms")
        
        # Save renamed molecule
        output_file = Path("output_renamed.mol2")
        writer = Mol2Writer(renamed_mol, output_file)
        writer.write()
        print(f"   ✓ Saved to: {output_file}")
    else:
        print("\n7. Skipping renaming (match percentage < 80%)")
    
    # Show unmatched atoms if any
    if result.unmatched_atoms:
        print(f"\n8. Unmatched atoms ({len(result.unmatched_atoms)}):")
        for atom_id in sorted(result.unmatched_atoms)[:5]:  # Show first 5
            atom = target.atoms[atom_id]
            print(f"   - {atom_id}: {atom.name} ({atom.element}, {atom.type})")
        if len(result.unmatched_atoms) > 5:
            print(f"   ... and {len(result.unmatched_atoms) - 5} more")
    
    print("\n" + "=" * 50)
    print("Example completed successfully!")


if __name__ == "__main__":
    main()
