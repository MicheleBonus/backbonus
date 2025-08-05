# backbonus/cli.py
"""
Enhanced command-line interface for BackBonus.

This module provides the main entry point for the BackBonus tool with
support for cross-type-system correspondence finding and comprehensive
reporting options.
"""

import sys
import logging
from pathlib import Path
from typing import Optional, Tuple, List
import time

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.logging import RichHandler
import yaml

from .core.molecule import AtomTypeSystem
from .core.parser import Mol2Parser
from .core.correspondence import AtomCorrespondence, MatchingStrategy
from .core.writer import Mol2Writer
from .atom_types.mapper import AtomTypeMapper
from .reporting.reporter import EnhancedReporter
from .config.settings import Config
from .utils.exceptions import BackBonusError


@click.command()
@click.option('--template', '-t', 
              type=click.Path(exists=True, path_type=Path),
              required=True, 
              help='Path to template mol2 file')
@click.option('--target', '-T', 
              type=click.Path(exists=True, path_type=Path),
              required=True, 
              help='Path to target mol2 file')
@click.option('--output', '-o', 
              type=click.Path(path_type=Path),
              help='Output file path')
@click.option('--rename/--no-rename', '-r/-R', 
              default=False,
              help='Enable/disable atom renaming based on correspondence')
@click.option('--detect-bonds/--no-detect-bonds', '-b/-B',
              default=False,
              help='Enable/disable automatic bond detection')
@click.option('--strategies', '-s', 
              multiple=True,
              type=click.Choice(['exact', 'cross', 'relaxed', 'element', 'subgraph']),
              help='Matching strategies to use (can specify multiple)')
@click.option('--formats', '-f', 
              multiple=True,
              type=click.Choice(['console', 'json', 'html', 'csv', 'mol2']),
              default=['console'],
              help='Output formats')
@click.option('--config', '-c', 
              type=click.Path(exists=True, path_type=Path),
              help='Configuration file (YAML)')
@click.option('--template-type', 
              type=click.Choice(['sybyl', 'amber', 'gaff', 'gaff2', 'auto']),
              default='auto',
              help='Template atom type system')
@click.option('--target-type', 
              type=click.Choice(['sybyl', 'amber', 'gaff', 'gaff2', 'auto']),
              default='auto',
              help='Target atom type system')
@click.option('--validate/--no-validate', '-V/-N',
              default=True,
              help='Enable/disable molecular structure validation')
@click.option('--timeout',
              type=float,
              default=30.0,
              help='Maximum time (seconds) for correspondence search')
@click.option('--dry-run', '-n', 
              is_flag=True,
              help='Preview changes without writing output')
@click.option('--verbose', '-v', 
              count=True,
              help='Increase verbosity (-v, -vv, -vvv)')
@click.option('--quiet', '-q', 
              is_flag=True,
              help='Suppress non-essential output')
@click.version_option(version='0.6.0', prog_name='BackBonus')
def main(template: Path, target: Path, output: Optional[Path], 
         rename: bool, detect_bonds: bool, strategies: Tuple[str],
         formats: Tuple[str], config: Optional[Path],
         template_type: str, target_type: str, validate: bool,
         timeout: float, dry_run: bool, verbose: int, quiet: bool):
    """
    BackBonus: Advanced Mol2 Atom Correspondence Tool
    
    Determines atom-wise correspondence between molecular structures with
    support for multiple atom type systems (SYBYL, AMBER, GAFF, GAFF2).
    
    Examples:
    
        # Basic usage with automatic type detection
        backbonus -t template.mol2 -T target.mol2
        
        # Cross-system matching with renaming
        backbonus -t template_gaff.mol2 -T target_sybyl.mol2 --rename
        
        # Multiple output formats with bond detection
        backbonus -t ref.mol2 -T query.mol2 -f console -f html -f json -b
        
        # Using specific strategies
        backbonus -t ref.mol2 -T query.mol2 -s cross -s relaxed
    """
    
    # Setup console and logging
    console = Console(quiet=quiet)
    
    # Configure logging
    log_level = logging.WARNING
    if verbose == 1:
        log_level = logging.INFO
    elif verbose >= 2:
        log_level = logging.DEBUG
    
    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        handlers=[RichHandler(console=console, rich_tracebacks=True)]
    )
    
    logger = logging.getLogger(__name__)
    
    # Load configuration
    cfg = Config(config)
    
    # Show header
    if not quiet:
        console.print(Panel.fit(
            "[bold]BackBonus v0.6.0[/bold]\n"
            "Advanced Mol2 Atom Correspondence Tool",
            border_style="blue"
        ))
    
    try:
        # Initialize atom type mapper
        console.print("\n[bold]Initializing atom type system...[/bold]")
        type_mapper = AtomTypeMapper()
        
        # Parse template
        console.print(f"\n[bold]Processing template:[/bold] {template}")
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True
        ) as progress:
            task = progress.add_task("Parsing template...", total=None)
            
            template_parser = Mol2Parser(
                template, 
                detect_bonds=detect_bonds,
                validate=validate,
                type_mapper=type_mapper
            )
            template_mol = template_parser.parse()
            
            # Override type system if specified
            if template_type != 'auto':
                template_mol.type_system = AtomTypeSystem(template_type)
            
            progress.update(task, completed=True)
        
        console.print(
            f"  ✓ Loaded {template_mol.name}: "
            f"{template_mol.atom_count} atoms, {template_mol.bond_count} bonds"
        )
        console.print(f"  ✓ Type system: {template_mol.type_system.value}")
        
        # Parse target
        console.print(f"\n[bold]Processing target:[/bold] {target}")
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console,
            transient=True
        ) as progress:
            task = progress.add_task("Parsing target...", total=None)
            
            target_parser = Mol2Parser(
                target, 
                detect_bonds=detect_bonds,
                validate=validate,
                type_mapper=type_mapper
            )
            target_mol = target_parser.parse()
            
            # Override type system if specified
            if target_type != 'auto':
                target_mol.type_system = AtomTypeSystem(target_type)
            
            progress.update(task, completed=True)
        
        console.print(
            f"  ✓ Loaded {target_mol.name}: "
            f"{target_mol.atom_count} atoms, {target_mol.bond_count} bonds"
        )
        console.print(f"  ✓ Type system: {target_mol.type_system.value}")
        
        # Find correspondence
        console.print("\n[bold]Finding atom correspondence...[/bold]")
        
        # Convert strategy names to enums
        strategy_list = None
        if strategies:
            strategy_map = {
                'exact': MatchingStrategy.EXACT,
                'cross': MatchingStrategy.CROSS_SYSTEM,
                'relaxed': MatchingStrategy.RELAXED,
                'element': MatchingStrategy.ELEMENT_ONLY,
                'subgraph': MatchingStrategy.SUBGRAPH
            }
            strategy_list = [strategy_map[s] for s in strategies]
        
        correspondence_finder = AtomCorrespondence(
            template_mol, target_mol, type_mapper
        )
        
        result = correspondence_finder.find_correspondence(
            strategies=strategy_list,
            timeout=timeout
        )
        
        # Report results
        reporter = EnhancedReporter(console)
        reporter.report_correspondence(
            result, template_mol, target_mol, list(formats), output
        )
        
        # Perform renaming if requested
        if rename and result.mapping and not dry_run:
            console.print("\n[bold]Renaming atoms...[/bold]")
            
            # Create renamed molecule
            renamed_mol = target_mol.copy()
            rename_count = 0
            
            for target_id, template_id in result.mapping.items():
                if target_id in renamed_mol.atoms and template_id in template_mol.atoms:
                    old_name = renamed_mol.atoms[target_id].name
                    new_name = template_mol.atoms[template_id].name
                    renamed_mol.atoms[target_id].name = new_name
                    rename_count += 1
                    
                    logger.debug(f"Renamed atom {target_id}: {old_name} → {new_name}")
            
            console.print(f"  ✓ Renamed {rename_count} atoms")
            
            # Write output mol2
            if output:
                mol2_output = output.with_suffix('.mol2')
            else:
                mol2_output = target.with_stem(f"{target.stem}_renamed")
            
            writer = Mol2Writer(renamed_mol, mol2_output)
            writer.write()
            console.print(f"  ✓ Written renamed structure to {mol2_output}")
        
        if dry_run:
            console.print("\n[yellow]DRY RUN - No files were modified[/yellow]")
        
        # Show summary
        if result.warnings:
            console.print("\n[yellow]Warnings:[/yellow]")
            for warning in result.warnings:
                console.print(f"  • {warning}")
        
        # Exit with appropriate code
        if result.match_percentage == 0:
            sys.exit(1)
        elif result.match_percentage < 100:
            sys.exit(2)
        else:
            sys.exit(0)
        
    except BackBonusError as e:
        console.print(f"\n[bold red]Error:[/bold red] {str(e)}")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[bold red]Unexpected error:[/bold red] {str(e)}")
        if verbose >= 2:
            console.print_exception()
        sys.exit(1)


if __name__ == "__main__":
    main()
