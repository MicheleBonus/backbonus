# backbonus/reporting/reporter.py
"""
Enhanced reporting module for BackBonus.
"""

from typing import List, Optional
from pathlib import Path
import json

from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from ..core.correspondence import CorrespondenceResult
from ..core.molecule import Molecule


class EnhancedReporter:
    """Enhanced reporting with multiple output formats."""
    
    def __init__(self, console: Console):
        self.console = console
    
    def report_correspondence(self, result: CorrespondenceResult,
                            template: Molecule, target: Molecule,
                            output_formats: List[str], 
                            output_path: Optional[Path] = None):
        """Generate reports in multiple formats."""
        
        if 'console' in output_formats:
            self._console_report(result, template, target)
        
        if 'json' in output_formats and output_path:
            self._json_report(result, template, target, 
                            output_path.with_suffix('.json'))
        
        if 'html' in output_formats and output_path:
            self._html_report(result, template, target,
                            output_path.with_suffix('.html'))
        
        if 'csv' in output_formats and output_path:
            self._csv_report(result, template, target,
                           output_path.with_suffix('.csv'))
    
    def _console_report(self, result: CorrespondenceResult,
                       template: Molecule, target: Molecule):
        """Generate rich console output."""
        # Summary panel
        summary_lines = [
            f"[bold]Strategy:[/bold] {result.strategy_used.value}",
            f"[bold]Matched:[/bold] {len(result.mapping)}/{len(target.atoms)} "
            f"({result.match_percentage:.1f}%)",
            f"[bold]Confidence:[/bold] {result.confidence:.2f}",
            f"[bold]Time:[/bold] {result.execution_time:.3f}s"
        ]
        
        if template.type_system != target.type_system:
            summary_lines.append(
                f"[bold]Type Systems:[/bold] {template.type_system.value} → "
                f"{target.type_system.value}"
            )
        
        self.console.print(Panel(
            "\n".join(summary_lines),
            title="Correspondence Summary",
            border_style="green" if result.match_percentage == 100 else "yellow"
        ))
        
        # Correspondence table
        if result.mapping:
            table = Table(title="Atom Correspondence", show_header=True)
            table.add_column("Target", style="cyan")
            table.add_column("", justify="center")
            table.add_column("Template", style="green")
            table.add_column("Type Match", justify="center")
            
            for target_id, template_id in sorted(result.mapping.items()):
                target_atom = target.atoms[target_id]
                template_atom = template.atoms[template_id]
                
                target_info = f"{target_id}: {target_atom.name} ({target_atom.type})"
                template_info = f"{template_id}: {template_atom.name} ({template_atom.type})"
                
                # Check type compatibility
                type_match = "✓" if target_atom.type == template_atom.type else "≈"
                
                table.add_row(target_info, "→", template_info, type_match)
            
            self.console.print(table)
        
        # Unmatched atoms
        if result.unmatched_atoms:
            self.console.print("\n[bold red]Unmatched atoms:[/bold red]")
            for atom_id in sorted(result.unmatched_atoms):
                atom = target.atoms[atom_id]
                self.console.print(
                    f"  • {atom_id}: {atom.name} ({atom.element}, {atom.type})"
                )
    
    def _json_report(self, result: CorrespondenceResult,
                    template: Molecule, target: Molecule,
                    output_path: Path):
        """Generate JSON report."""
        report_data = {
            'summary': {
                'template_file': str(template.name),
                'target_file': str(target.name),
                'template_type_system': template.type_system.value,
                'target_type_system': target.type_system.value,
                'strategy': result.strategy_used.value,
                'matched_atoms': len(result.mapping),
                'total_atoms': len(target.atoms),
                'match_percentage': result.match_percentage,
                'confidence': result.confidence,
                'execution_time': result.execution_time,
                'warnings': result.warnings
            },
            'correspondence': [
                {
                    'target': {
                        'id': target_id,
                        'name': target.atoms[target_id].name,
                        'type': target.atoms[target_id].type,
                        'element': target.atoms[target_id].element
                    },
                    'template': {
                        'id': template_id,
                        'name': template.atoms[template_id].name,
                        'type': template.atoms[template_id].type,
                        'element': template.atoms[template_id].element
                    }
                }
                for target_id, template_id in result.mapping.items()
            ],
            'unmatched_atoms': [
                {
                    'id': atom_id,
                    'name': target.atoms[atom_id].name,
                    'type': target.atoms[atom_id].type,
                    'element': target.atoms[atom_id].element
                }
                for atom_id in result.unmatched_atoms
            ]
        }
        
        with open(output_path, 'w') as f:
            json.dump(report_data, f, indent=2)
        
        self.console.print(f"[green]JSON report saved to {output_path}[/green]")
    
    def _html_report(self, result: CorrespondenceResult,
                    template: Molecule, target: Molecule,
                    output_path: Path):
        """Generate HTML report."""
        from jinja2 import Template
        
        html_template = Template('''
<!DOCTYPE html>
<html>
<head>
    <title>BackBonus Correspondence Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .summary { background: #f0f0f0; padding: 15px; border-radius: 5px; }
        table { border-collapse: collapse; width: 100%; margin-top: 20px; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #4CAF50; color: white; }
        tr:nth-child(even) { background-color: #f2f2f2; }
        .unmatched { color: red; margin-top: 20px; }
        .stats { display: flex; justify-content: space-around; margin: 20px 0; }
        .stat-box { text-align: center; padding: 10px; background: #e0e0e0; border-radius: 5px; }
    </style>
</head>
<body>
    <h1>BackBonus Atom Correspondence Report</h1>
    
    <div class="summary">
        <h2>Summary</h2>
        <div class="stats">
            <div class="stat-box">
                <h3>{{ result.match_percentage|round(1) }}%</h3>
                <p>Atoms Matched</p>
            </div>
            <div class="stat-box">
                <h3>{{ result.confidence|round(2) }}</h3>
                <p>Confidence Score</p>
            </div>
            <div class="stat-box">
                <h3>{{ result.strategy_used.value }}</h3>
                <p>Strategy Used</p>
            </div>
            <div class="stat-box">
                <h3>{{ result.execution_time|round(3) }}s</h3>
                <p>Execution Time</p>
            </div>
        </div>
        <p><strong>Type Systems:</strong> {{ template.type_system.value }} → {{ target.type_system.value }}</p>
    </div>
    
    <h2>Atom Correspondence</h2>
    <table>
        <tr>
            <th>Target ID</th>
            <th>Target Name</th>
            <th>Target Type</th>
            <th>Template ID</th>
            <th>Template Name</th>
            <th>Template Type</th>
        </tr>
        {% for target_id, template_id in result.mapping.items() %}
        <tr>
            <td>{{ target_id }}</td>
            <td>{{ target.atoms[target_id].name }}</td>
            <td>{{ target.atoms[target_id].type }}</td>
            <td>{{ template_id }}</td>
            <td>{{ template.atoms[template_id].name }}</td>
            <td>{{ template.atoms[template_id].type }}</td>
        </tr>
        {% endfor %}
    </table>
    
    {% if result.unmatched_atoms %}
    <div class="unmatched">
        <h2>Unmatched Atoms</h2>
        <ul>
            {% for atom_id in result.unmatched_atoms %}
            <li>{{ atom_id }}: {{ target.atoms[atom_id].name }} ({{ target.atoms[atom_id].type }})</li>
            {% endfor %}
        </ul>
    </div>
    {% endif %}
</body>
</html>
        ''')
        
        html_content = html_template.render(
            result=result,
            template=template,
            target=target
        )
        
        with open(output_path, 'w') as f:
            f.write(html_content)
        
        self.console.print(f"[green]HTML report saved to {output_path}[/green]")
    
    def _csv_report(self, result: CorrespondenceResult,
                   template: Molecule, target: Molecule,
                   output_path: Path):
        """Generate CSV report."""
        import csv
        
        with open(output_path, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Target_ID', 'Target_Name', 'Target_Type', 
                           'Template_ID', 'Template_Name', 'Template_Type'])
            
            for target_id, template_id in sorted(result.mapping.items()):
                target_atom = target.atoms[target_id]
                template_atom = template.atoms[template_id]
                writer.writerow([
                    target_id, target_atom.name, target_atom.type,
                    template_id, template_atom.name, template_atom.type
                ])
        
        self.console.print(f"[green]CSV report saved to {output_path}[/green]")
