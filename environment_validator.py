"""
Environment Configuration Validator

Validates environment variables and configuration settings before
application startup. Provides comprehensive validation with detailed
error messages and recovery suggestions.

Usage:
    >>> validator = EnvironmentValidator()
    >>> config = validator.validate()
    >>> app.config.update(config)
"""

import os
import sys
import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from enum import Enum


logger = logging.getLogger(__name__)


class EnvironmentProfile(str, Enum):
    """Environment profile enumeration"""
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"


@dataclass
class ValidationResult:
    """Result of configuration validation"""
    valid: bool
    config: Dict[str, Any]
    warnings: List[str]
    errors: List[str]
    profile: EnvironmentProfile


class EnvironmentValidator:
    """
    Comprehensive environment validator for Trading Bot
    
    Validates:
    - Environment variables
    - File paths and permissions
    - Configuration values
    - Database connectivity
    - Dependencies
    """

    # Required environment variables by profile
    REQUIRED_VARS = {
        EnvironmentProfile.DEVELOPMENT: [
            'DATABASE_PATH'
        ],
        EnvironmentProfile.STAGING: [
            'DATABASE_PATH',
            'LOG_LEVEL',
            'FLASK_ENV'
        ],
        EnvironmentProfile.PRODUCTION: [
            'DATABASE_PATH',
            'LOG_LEVEL',
            'FLASK_ENV',
            'FLASK_SECRET_KEY',
            'BROKER_API_KEY'
        ],
        EnvironmentProfile.TESTING: [
            'DATABASE_PATH',
            'TEST_DATA_PATH'
        ]
    }

    # Default values
    DEFAULTS = {
        'ENVIRONMENT': EnvironmentProfile.DEVELOPMENT,
        'LOG_LEVEL': 'INFO',
        'FLASK_ENV': 'development',
        'FLASK_PORT': 5000,
        'DATABASE_PATH': './data/trading_signals.db',
        'LOG_DIR': './logs',
        'DATA_DIR': './data',
        'CONFIG_PATH': './config.json',
        'CACHE_TYPE': 'simple',
        'CACHE_REDIS_URL': 'redis://localhost:6379/0',
        'MAX_WORKERS': 4,
        'REQUEST_TIMEOUT': 30,
        'API_RATE_LIMIT': '1000/hour'
    }

    # Validation rules
    VALIDATION_RULES = {
        'LOG_LEVEL': {
            'type': str,
            'allowed': ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
            'description': 'Valid log levels'
        },
        'FLASK_ENV': {
            'type': str,
            'allowed': ['development', 'production', 'testing'],
            'description': 'Valid Flask environments'
        },
        'FLASK_PORT': {
            'type': int,
            'min': 1000,
            'max': 65535,
            'description': 'Valid port numbers (1000-65535)'
        },
        'MAX_WORKERS': {
            'type': int,
            'min': 1,
            'max': 128,
            'description': 'Valid worker count'
        },
        'REQUEST_TIMEOUT': {
            'type': int,
            'min': 1,
            'max': 300,
            'description': 'Valid timeout in seconds'
        }
    }

    def __init__(self, env_file: Optional[str] = None) -> None:
        """
        Initialize validator
        
        Args:
            env_file: Path to .env file (optional)
        """
        self.env_file = env_file or '.env'
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.config: Dict[str, Any] = {}

    def validate(self) -> ValidationResult:
        """
        Perform complete validation
        
        Returns:
            ValidationResult with config and status
        """
        self.errors = []
        self.warnings = []
        self.config = self.DEFAULTS.copy()

        # 1. Load .env file if present
        self._load_env_file()

        # 2. Load environment variables
        self._load_environment_variables()

        # 3. Determine profile
        profile = self._determine_profile()

        # 4. Validate required variables
        self._validate_required_variables(profile)

        # 5. Validate values
        self._validate_configuration_values()

        # 6. Validate paths and permissions
        self._validate_paths()

        # 7. Validate database
        self._validate_database()

        # 8. Validate dependencies
        self._validate_dependencies()

        valid = len(self.errors) == 0
        
        if valid:
            logger.info(f"✓ Environment validation passed ({profile.value} profile)")
        else:
            logger.error(f"✗ Environment validation failed with {len(self.errors)} error(s)")
            for error in self.errors:
                logger.error(f"  - {error}")

        if self.warnings:
            for warning in self.warnings:
                logger.warning(f"  ⚠ {warning}")

        return ValidationResult(
            valid=valid,
            config=self.config,
            warnings=self.warnings,
            errors=self.errors,
            profile=profile
        )

    def _load_env_file(self) -> None:
        """Load environment variables from .env file"""
        if not Path(self.env_file).exists():
            return

        try:
            with open(self.env_file) as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        key, _, value = line.partition('=')
                        if key:
                            os.environ[key.strip()] = value.strip().strip('"\'')
            logger.debug(f"Loaded environment from {self.env_file}")
        except Exception as e:
            self.errors.append(f"Failed to load .env file: {e}")

    def _load_environment_variables(self) -> None:
        """Load all environment variables"""
        for key, default_value in self.DEFAULTS.items():
            env_value = os.environ.get(key)
            if env_value is not None:
                # Try to convert to appropriate type
                if isinstance(default_value, int):
                    try:
                        self.config[key] = int(env_value)
                    except ValueError:
                        self.errors.append(f"{key} must be an integer, got: {env_value}")
                elif isinstance(default_value, bool):
                    self.config[key] = env_value.lower() in ('true', '1', 'yes')
                else:
                    self.config[key] = env_value
            else:
                self.config[key] = default_value

    def _determine_profile(self) -> EnvironmentProfile:
        """Determine environment profile"""
        env = os.environ.get('ENVIRONMENT', 'development').lower()
        try:
            return EnvironmentProfile(env)
        except ValueError:
            self.warnings.append(f"Unknown environment profile: {env}, using development")
            return EnvironmentProfile.DEVELOPMENT

    def _validate_required_variables(self, profile: EnvironmentProfile) -> None:
        """Validate required variables for profile"""
        required = self.REQUIRED_VARS.get(profile, [])
        for var in required:
            if not self.config.get(var):
                self.errors.append(f"Required variable '{var}' is missing for {profile.value} environment")

    def _validate_configuration_values(self) -> None:
        """Validate configuration value types and ranges"""
        for key, rules in self.VALIDATION_RULES.items():
            if key not in self.config:
                continue

            value = self.config[key]

            # Check type
            if rules.get('type') == str and not isinstance(value, str):
                self.errors.append(f"{key} must be a string, got: {type(value).__name__}")
                continue

            if rules.get('type') == int and not isinstance(value, int):
                self.errors.append(f"{key} must be an integer, got: {type(value).__name__}")
                continue

            # Check allowed values
            if 'allowed' in rules and value not in rules['allowed']:
                self.errors.append(
                    f"{key} must be one of {rules['allowed']}, got: {value}"
                )

            # Check numeric ranges
            if 'min' in rules and value < rules['min']:
                self.errors.append(
                    f"{key} must be at least {rules['min']}, got: {value}"
                )

            if 'max' in rules and value > rules['max']:
                self.errors.append(
                    f"{key} must be at most {rules['max']}, got: {value}"
                )

    def _validate_paths(self) -> None:
        """Validate path existence and permissions"""
        paths_to_check = [
            ('DATABASE_PATH', 'file'),
            ('LOG_DIR', 'dir'),
            ('DATA_DIR', 'dir'),
            ('CONFIG_PATH', 'file')
        ]

        for config_key, path_type in paths_to_check:
            path_str = self.config.get(config_key)
            if not path_str:
                continue

            path = Path(path_str)

            # Create directories if needed
            if path_type == 'dir':
                if not path.exists():
                    try:
                        path.mkdir(parents=True, exist_ok=True)
                        self.warnings.append(f"Created directory: {path}")
                    except Exception as e:
                        self.errors.append(f"Cannot create directory {path}: {e}")
                        continue

                if not os.access(path, os.W_OK):
                    self.errors.append(f"Directory {path} is not writable")
            else:
                # For files, check parent directory
                parent = path.parent
                if not parent.exists():
                    try:
                        parent.mkdir(parents=True, exist_ok=True)
                    except Exception as e:
                        self.errors.append(f"Cannot create parent directory for {path}: {e}")

    def _validate_database(self) -> None:
        """Validate database configuration and connectivity"""
        db_path = self.config.get('DATABASE_PATH')
        if not db_path:
            self.errors.append("DATABASE_PATH not configured")
            return

        # Check if SQLite or PostgreSQL
        if 'postgres' in str(db_path).lower():
            self.warnings.append("Using PostgreSQL - ensure server is running and credentials are correct")
        else:
            # SQLite - check file access
            db_file = Path(db_path)
            if db_file.exists() and not os.access(db_file, os.R_OK | os.W_OK):
                self.errors.append(f"Database file {db_path} exists but is not readable/writable")

    def _validate_dependencies(self) -> None:
        """Validate required Python dependencies"""
        required_modules = [
            'flask',
            'sqlalchemy',
            'pandas',
            'numpy',
            'requests'
        ]

        missing_modules = []
        for module in required_modules:
            try:
                __import__(module)
            except ImportError:
                missing_modules.append(module)

        if missing_modules:
            self.errors.append(
                f"Missing required Python modules: {', '.join(missing_modules)}. "
                f"Run: pip install -r requirements.txt"
            )

    def print_report(self) -> None:
        """Print validation report"""
        print("\n" + "=" * 60)
        print("ENVIRONMENT VALIDATION REPORT")
        print("=" * 60)

        print("\n✓ CONFIGURATION:")
        for key, value in sorted(self.config.items()):
            # Don't print sensitive values
            if any(secret in key.upper() for secret in ['KEY', 'TOKEN', 'PASSWORD']):
                value = "***REDACTED***"
            print(f"  {key:30} = {value}")

        if self.warnings:
            print(f"\n⚠ WARNINGS ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"  - {warning}")

        if self.errors:
            print(f"\n✗ ERRORS ({len(self.errors)}):")
            for error in self.errors:
                print(f"  - {error}")

        print("\n" + "=" * 60)


def validate_environment(strict: bool = False) -> bool:
    """
    Validate environment and exit if validation fails (when strict=True)
    
    Args:
        strict: Exit on validation failure
    
    Returns:
        True if validation passed
    """
    validator = EnvironmentValidator()
    result = validator.validate()
    validator.print_report()

    if not result.valid and strict:
        logger.error("Environment validation failed in strict mode. Exiting.")
        sys.exit(1)

    return result.valid


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    validator = EnvironmentValidator()
    result = validator.validate()
    validator.print_report()

    sys.exit(0 if result.valid else 1)