"""
Helper Utilities Module
This module contains utility functions used across the project.
"""

import logging
from datetime import datetime


def setup_logging(log_level=logging.INFO, log_file=None):
    """
    Set up logging configuration for the project.
    
    Args:
        log_level: Logging level (default: INFO)
        log_file (str): Optional file path for logging output
        
    Returns:
        logging.Logger: Configured logger instance
    """
    logger = logging.getLogger(__name__)
    logger.setLevel(log_level)
    
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (if specified)
    if log_file:
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def get_timestamp():
    """
    Get current timestamp as a formatted string.
    
    Returns:
        str: Current timestamp
    """
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def validate_config(config_dict, required_keys):
    """
    Validate that a configuration dictionary contains all required keys.
    
    Args:
        config_dict (dict): Configuration dictionary to validate
        required_keys (list): List of required keys
        
    Returns:
        bool: True if valid, False otherwise
        
    Raises:
        ValueError: If required keys are missing
    """
    missing_keys = [key for key in required_keys if key not in config_dict]
    
    if missing_keys:
        raise ValueError(f"Missing required configuration keys: {missing_keys}")
    
    return True


if __name__ == "__main__":
    print("Helper utilities module - Placeholder")
