# BackBonus Examples

This directory contains example scripts and sample molecules demonstrating BackBonus usage.

## Contents

- `basic_usage.py` - Basic example showing core functionality
- `cross_system_matching.py` - Example of matching across different atom type systems
- `sample_molecules/` - Sample mol2 files for testing

## Running Examples

Make sure BackBonus is installed:

```bash
pip install backbonus
```

Then run any example:

```bash
python basic_usage.py
```

## Sample Molecules

The `sample_molecules/` directory contains mol2 files with different atom type systems:

- `template_sybyl.mol2` - Molecule with SYBYL atom types
- `target_gaff.mol2` - Same molecule with GAFF atom types  
- `target_gaff2.mol2` - Same molecule with GAFF2 atom types
- `target_amber.mol2` - Same molecule with AMBER atom types

These files can be used to test cross-system matching capabilities.
