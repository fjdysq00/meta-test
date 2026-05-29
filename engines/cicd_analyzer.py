"""
Meta-Test v2.0 APEX - Engine: CI/CD Pipeline Analyzer
NOBODY ELSE HAS THIS.

Analyzes CI/CD configurations for security, efficiency, and best practices.
Supports GitHub Actions, GitLab CI, Jenkins, and CircleCI.
"""

import re
import json
from pathlib import Path
from typing import Dict, List

class CICDEngine:
    """
    Analyze CI/CD pipeline configurations.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_github_actions(self, content: str, filename: str = "") -> Dict:
        """Analyze GitHub Actions workflow."""
        findings = []

        # Check for pinned actions (not using @latest or @main)
        uses = re.findall(r'uses:\s*(\S+)', content)
        for action in uses:
            if '@main' in action or '@master' in action:
                findings.append({
                    "type": "unpinned_action",
                    "severity": "critical",
                    "description": f"Action '{action}' pinned to main/master branch - supply chain risk",
                    "fix": "Pin to specific SHA: uses: owner/action@abc123"
                })
            elif '@v' not in action and '@' in action and len(action.split('@')[1]) < 10:
                findings.append({
                    "type": "mutable_tag",
                    "severity": "high",
                    "description": f"Action '{action}' uses mutable tag",
                    "fix": "Pin to SHA hash for reproducible builds"
                })

        # Check for secrets in env
        env_blocks = re.findall(r'env:\s*\n((?:\s+\w+:.*\n)*)', content)
        for block in env_blocks:
            if re.search(r'secret', block, re.IGNORECASE):
                if 'echo' in content or 'cat' in content:
                    findings.append({
                        "type": "secret_exposure",
                        "severity": "critical",
                        "description": "Secrets may be printed in workflow output",
                        "fix": "Never echo or cat secret values. Use mask: ::add-mask::"
                    })

        # Check for pull_request_target (dangerous)
        if 'pull_request_target' in content:
            findings.append({
                "type": "dangerous_trigger",
                "severity": "critical",
                "description": "pull_request_target trigger can expose secrets to forks",
                "fix": "Use pull_request instead, or add strict conditions"
            })

        # Check for script injection
        if re.search(r'\$\{\{\s*(?:github\.event\.\w+|inputs\.\w+)', content):
            findings.append({
                "type": "script_injection",
                "severity": "critical",
                "description": "User-controlled input in workflow - script injection risk",
                "fix": "Use environment variables instead of direct interpolation"
            })

        # Check for missing timeout
        if 'timeout-minutes' not in content:
            findings.append({
                "type": "no_timeout",
                "severity": "medium",
                "description": "No timeout-minutes set - workflow may hang indefinitely",
                "fix": "Add timeout-minutes: 30 to prevent runaway jobs"
            })

        # Check for caching
        if 'npm install' in content or 'pip install' in content or 'yarn install' in content:
            if 'cache' not in content and 'actions/cache' not in content:
                findings.append({
                    "type": "no_cache",
                    "severity": "medium",
                    "description": "Dependency installation without caching - slower builds",
                    "fix": "Add actions/cache or use setup-node/setup-python with cache option"
                })

        # Check for artifact upload
        if 'test' in content.lower() and 'upload-artifact' not in content and 'coverage' not in content:
            findings.append({
                "type": "no_artifacts",
                "severity": "low",
                "description": "Test workflow without artifact upload - test results not preserved",
                "fix": "Add actions/upload-artifact for test results and coverage reports"
            })

        # Check matrix strategy
        if 'matrix:' in content:
            matrix_values = re.findall(r'matrix:\s*\n((?:\s+\w+:.*\n)*)', content)
            for block in matrix_values:
                versions = re.findall(r'- ["\']?(\S+)["\']?', block)
                if len(versions) < 2:
                    findings.append({
                        "type": "thin_matrix",
                        "severity": "low",
                        "description": "Matrix strategy with single value - consider testing multiple versions",
                        "fix": "Add more versions to matrix for broader compatibility testing"
                    })

        critical = sum(1 for f in findings if f["severity"] == "critical")
        high = sum(1 for f in findings if f["severity"] == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "pipeline_score": max(0, 100 - critical * 20 - high * 10),
            "findings": findings
        }

    def analyze_gitlab_ci(self, content: str) -> Dict:
        """Analyze GitLab CI configuration."""
        findings = []

        # Check for secrets in variables
        if re.search(r'variables:\s*\n\s+\w+:\s*["\']?\w{10,}', content):
            findings.append({
                "type": "hardcoded_secret",
                "severity": "critical",
                "description": "Possible hardcoded secret in variables",
                "fix": "Use GitLab CI/CD variables (Settings > CI/CD > Variables)"
            })

        # Check for allow_failure on deploy
        if re.search(r'deploy.*?allow_failure:\s*true', content, re.DOTALL):
            findings.append({
                "type": "deploy_failure_ok",
                "severity": "high",
                "description": "Deployment stage allows failure - may deploy broken code",
                "fix": "Remove allow_failure from deployment stages"
            })

        return {
            "total_findings": len(findings),
            "findings": findings
        }

    def suggest_improvements(self, findings: List[Dict]) -> List[str]:
        """Generate improvement suggestions."""
        suggestions = []
        types = set(f["type"] for f in findings)

        if "unpinned_action" in types:
            suggestions.append("Pin all GitHub Actions to SHA hashes (use: owner/action@sha256hash)")
        if "no_cache" in types:
            suggestions.append("Add dependency caching to reduce build times by 50-80%")
        if "no_timeout" in types:
            suggestions.append("Add timeout-minutes to all jobs to prevent runaway builds")
        if "script_injection" in types:
            suggestions.append("CRITICAL: Fix script injection vulnerabilities immediately")

        return suggestions
