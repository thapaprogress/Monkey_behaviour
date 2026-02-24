import os
import yaml
from dotenv import load_dotenv

def load_system_config(config_path=None):
    """
    Load configuration from yaml file and environment variables.
    """
    load_dotenv()
    
    if config_path is None:
        # Default to ../config/thresholds.yaml relative to this file
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        config_path = os.path.join(base_dir, 'config', 'thresholds.yaml')
    
    if not os.path.exists(config_path):
        print(f"Warning: Config file not found at {config_path}")
        return {}

    with open(config_path, 'r') as f:
        config = yaml.safe_load(f) or {}

    # Override or inject env vars if needed (future proofing)
    # config['slack_token'] = os.getenv('SLACK_BOT_TOKEN')
    
    return config
