# backbonus/config/settings.py
"""
Configuration management (simplified).
"""

from pathlib import Path
from typing import Dict, Any, Optional
import yaml


class Config:
    """Configuration management for BackBonus."""
    
    def __init__(self, config_file: Optional[Path] = None):
        self.config = self._load_defaults()
        if config_file and config_file.exists():
            self._load_from_file(config_file)
    
    def _load_defaults(self) -> Dict[str, Any]:
        """Load default configuration."""
        return {
            'matching': {
                'strategies': ['cross', 'relaxed', 'element', 'subgraph'],
                'timeout': 30,
            },
            'bond_detection': {
                'tolerance': 0.45,
                'max_bond_length': 3.0,
            },
            'output': {
                'formats': ['console'],
                'include_charges': True,
            }
        }
    
    def _load_from_file(self, config_file: Path):
        """Load configuration from YAML file."""
        with open(config_file, 'r') as f:
            user_config = yaml.safe_load(f)
        self._deep_merge(self.config, user_config)
    
    def _deep_merge(self, base: Dict, update: Dict):
        """Deep merge two dictionaries."""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value
