"""
Configuration loader with environment variable support
"""
import os
import yaml
import re


def load_config_with_env(config_path):
    """
    Load YAML config and replace ${VAR:default} patterns with environment variables
    """
    with open(config_path, 'r') as f:
        content = f.read()
    
    # Replace ${VAR:default} with environment variable or default value
    def replace_env_var(match):
        var_name = match.group(1)
        default_value = match.group(2) if match.group(2) else ''
        return os.getenv(var_name, default_value)
    
    # Pattern: ${VAR:default} or ${VAR}
    pattern = r'\$\{([A-Z_]+):?([^}]*)\}'
    content = re.sub(pattern, replace_env_var, content)
    
    config = yaml.safe_load(content)
    return config
