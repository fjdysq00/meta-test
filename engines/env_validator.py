"""
Meta-Test v2.0 APEX - Engine: Environment & Config Validator
NOBODY ELSE HAS THIS.

Validates environment configuration files (.env, config.yaml, etc.)
for security issues, missing variables, and consistency.
"""

import re
import json
from pathlib import Path
from typing import Dict, List

class EnvValidatorEngine:
    """
    Validate environment and configuration files.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_env_files(self, project_root: str) -> Dict:
        """Analyze .env files for security and completeness issues."""
        root = Path(project_root)
        findings = []

        env_files = list(root.glob('.env*'))
        gitignore = (root / '.gitignore').read_text(encoding='utf-8', errors='ignore') if (root / '.gitignore').exists() else ""

        # Check if .env is in .gitignore
        env_in_gitignore = '.env' in gitignore
        for env_file in env_files:
            if env_file.name == '.env.example' or env_file.name == '.env.template':
                continue

            if env_file.name == '.env' and not env_in_gitignore:
                findings.append({
                    "type": "env_in_vcs",
                    "severity": "critical",
                    "file": str(env_file),
                    "description": ".env file NOT in .gitignore - will be committed",
                    "fix": "Add .env to .gitignore immediately"
                })

            content = env_file.read_text(encoding='utf-8', errors='ignore')
            findings.extend(self._check_env_content(content, str(env_file)))

        # Compare .env vs .env.example
        env_example = root / '.env.example'
        if env_example.exists() and (root / '.env').exists():
            findings.extend(self._compare_env_files(root / '.env', env_example))

        critical = sum(1 for f in findings if f.get("severity") == "critical")
        high = sum(1 for f in findings if f.get("severity") == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "env_files_found": len(env_files),
            "env_in_gitignore": env_in_gitignore,
            "config_score": max(0, 100 - critical * 20 - high * 8),
            "findings": findings
        }

    def _check_env_content(self, content: str, filename: str) -> List[Dict]:
        """Check content of an env file for issues."""
        findings = []

        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            if '=' not in line:
                continue

            key, _, value = line.partition('=')
            key = key.strip()
            value = value.strip().strip('"\'')

            # Check for real secrets in non-example files
            if '.example' not in filename and '.template' not in filename:
                if value and value not in ('', 'null', 'none', 'changeme', 'xxx', 'TODO', 'your_key_here'):
                    if any(kw in key.upper() for kw in ['SECRET', 'PASSWORD', 'TOKEN', 'API_KEY', 'PRIVATE']):
                        if len(value) > 5:  # Not just a placeholder
                            findings.append({
                                "type": "real_secret",
                                "severity": "high",
                                "file": filename,
                                "key": key[:20],
                                "description": f"Possible real secret value for {key}",
                                "fix": "Use environment variable injection or secret manager"
                            })

            # Check for weak defaults
            if value in ('password', 'admin', '123456', 'secret', 'changeme', 'default'):
                findings.append({
                    "type": "weak_default",
                    "severity": "high",
                    "file": filename,
                    "key": key,
                    "description": f"Weak default value for {key}",
                    "fix": "Use a strong random value or secret manager"
                })

            # Check for debug mode
            if key.upper() in ('DEBUG', 'NODE_ENV', 'FLASK_ENV', 'DJANGO_DEBUG') and value.lower() in ('true', '1', 'development', 'yes'):
                findings.append({
                    "type": "debug_enabled",
                    "severity": "medium",
                    "file": filename,
                    "key": key,
                    "description": f"Debug/development mode enabled: {key}={value}",
                    "fix": "Ensure debug mode is disabled in production"
                })

        return findings

    def _compare_env_files(self, env_path: Path, example_path: Path) -> List[Dict]:
        """Compare .env with .env.example for missing variables."""
        findings = []

        def parse_keys(filepath: Path) -> set:
            keys = set()
            for line in filepath.read_text(encoding='utf-8', errors='ignore').split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    keys.add(line.split('=')[0].strip())
            return keys

        env_keys = parse_keys(env_path)
        example_keys = parse_keys(example_path)

        missing = example_keys - env_keys
        extra = env_keys - example_keys

        if missing:
            findings.append({
                "type": "missing_vars",
                "severity": "medium",
                "description": f"{len(missing)} variables in .env.example but missing from .env",
                "variables": list(missing)[:10]
            })

        if extra:
            findings.append({
                "type": "undocumented_vars",
                "severity": "low",
                "description": f"{len(extra)} variables in .env but not in .env.example",
                "variables": list(extra)[:10]
            })

        return findings

    def check_config_json(self, content: str, filename: str = "config.json") -> Dict:
        """Validate JSON config files."""
        findings = []

        try:
            config = json.loads(content)
        except json.JSONDecodeError as e:
            findings.append({
                "type": "invalid_json",
                "severity": "critical",
                "description": f"Invalid JSON: {e}",
                "fix": "Fix JSON syntax error"
            })
            return {"total_findings": len(findings), "findings": findings}

        # Check for secrets in config
        self._find_secrets_in_dict(config, "", findings)

        # Check for hardcoded URLs
        content_str = json.dumps(config)
        if re.search(r'https?://localhost|https?://127\.0\.0\.1', content_str):
            findings.append({
                "type": "hardcoded_url",
                "severity": "medium",
                "description": "Hardcoded localhost URL in config",
                "fix": "Use environment variables for URLs"
            })

        return {
            "total_findings": len(findings),
            "findings": findings
        }

    def _find_secrets_in_dict(self, d: dict, path: str, findings: list):
        """Recursively find secrets in config dict."""
        for key, value in d.items():
            current_path = f"{path}.{key}" if path else key

            if isinstance(value, dict):
                self._find_secrets_in_dict(value, current_path, findings)
            elif isinstance(value, str):
                if any(kw in key.upper() for kw in ['SECRET', 'PASSWORD', 'TOKEN', 'KEY', 'CREDENTIAL']):
                    if value and len(value) > 5:
                        findings.append({
                            "type": "secret_in_config",
                            "severity": "high",
                            "description": f"Secret at path '{current_path}'",
                            "fix": f"Move {current_path} to environment variable or secret manager"
                        })
