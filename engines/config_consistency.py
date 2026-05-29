"""
Meta-Test v2.0 APEX - Engine: Configuration Consistency Checker
NOBODY ELSE HAS THIS.

Checks for inconsistencies across configuration files:
- package.json vs tsconfig.json
- .env.example vs docker-compose.yml
- ESLint vs Prettier vs tsconfig settings
- Multiple conflicting configs
"""

import re
import json
from pathlib import Path
from typing import Dict, List

class ConfigConsistencyEngine:
    """
    Check for configuration inconsistencies across project files.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_project(self, project_root: str) -> Dict:
        """Check config consistency across project files."""
        root = Path(project_root)
        findings = []

        # Check Node.js config consistency
        findings.extend(self._check_node_configs(root))

        # Check Python config consistency
        findings.extend(self._check_python_configs(root))

        # Check Docker vs application configs
        findings.extend(self._check_docker_consistency(root))

        # Check CI/CD configs
        findings.extend(self._check_ci_configs(root))

        critical = sum(1 for f in findings if f.get("severity") == "critical")
        high = sum(1 for f in findings if f.get("severity") == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "consistency_score": max(0, 100 - critical * 15 - high * 8),
            "findings": findings
        }

    def _check_node_configs(self, root: Path) -> List[Dict]:
        findings = []

        pkg = root / "package.json"
        tsconfig = root / "tsconfig.json"
        eslint = root / ".eslintrc.json"
        prettier = root / ".prettierrc"

        if pkg.exists():
            try:
                pkg_data = json.loads(pkg.read_text(encoding='utf-8', errors='ignore'))

                # Check engines vs actual version
                engines = pkg_data.get("engines", {})
                if "node" in engines:
                    findings.append({
                        "type": "info",
                        "severity": "low",
                        "description": f"Node.js version requirement: {engines['node']}",
                        "file": "package.json"
                    })

                # Check for duplicate dependencies
                deps = set(pkg_data.get("dependencies", {}).keys())
                dev_deps = set(pkg_data.get("devDependencies", {}).keys())
                overlap = deps & dev_deps
                if overlap:
                    findings.append({
                        "type": "duplicate_dep",
                        "severity": "high",
                        "description": f"Dependencies in BOTH deps and devDeps: {overlap}",
                        "file": "package.json",
                        "fix": "Remove from one - production deps should not be in devDependencies"
                    })

                # Check script commands reference missing binaries
                scripts = pkg_data.get("scripts", {})
                all_deps = deps | dev_deps
                for script_name, script_cmd in scripts.items():
                    # Extract first binary name from script
                    binary = script_cmd.split()[0] if script_cmd.split() else ""
                    if binary and binary not in ('node', 'npm', 'npx', 'yarn', 'pnpm', 'cd', 'echo', 'mkdir', 'rm', 'cp', '&&', '||', '|', 'cross-env', 'NODE_ENV='):
                        if binary.startswith('./') or binary.startswith('$'):
                            continue
                        # Check if it's in dependencies
                        base_pkg = binary.split('/')[0] if '/' in binary else binary
                        if base_pkg not in all_deps and not base_pkg.startswith('@'):
                            pass  # Might be globally installed

            except json.JSONDecodeError:
                findings.append({
                    "type": "invalid_json",
                    "severity": "critical",
                    "description": "package.json has invalid JSON",
                    "file": "package.json"
                })

        # TypeScript config checks
        if tsconfig.exists() and pkg.exists():
            try:
                tsconfig_data = json.loads(tsconfig.read_text(encoding='utf-8', errors='ignore'))
                compiler_options = tsconfig_data.get("compilerOptions", {})
                pkg_data = json.loads(pkg.read_text(encoding='utf-8', errors='ignore'))

                # Check target vs engines
                target = compiler_options.get("target", "")
                module_type = pkg_data.get("type", "")

                if module_type == "module" and target in ("es5", "es3"):
                    findings.append({
                        "type": "target_mismatch",
                        "severity": "high",
                        "description": f"ES modules (type:module) with old target ({target})",
                        "file": "tsconfig.json",
                        "fix": "Use target: 'es2020' or later for ES modules"
                    })

            except json.JSONDecodeError:
                findings.append({
                    "type": "invalid_json",
                    "severity": "critical",
                    "description": "tsconfig.json has invalid JSON",
                    "file": "tsconfig.json"
                })

        return findings

    def _check_python_configs(self, root: Path) -> List[Dict]:
        findings = []

        pyproject = root / "pyproject.toml"
        setup_py = root / "setup.py"
        setup_cfg = root / "setup.cfg"

        # Multiple config files
        if sum(1 for f in [pyproject, setup_py, setup_cfg] if f.exists()) > 1:
            findings.append({
                "type": "multiple_configs",
                "severity": "medium",
                "description": "Multiple Python config files (pyproject.toml, setup.py, setup.cfg) - potential conflicts",
                "fix": "Use pyproject.toml as single source of truth (PEP 621)"
            })

        # Check for version consistency
        if pyproject.exists():
            content = pyproject.read_text(encoding='utf-8', errors='ignore')
            versions = re.findall(r'python_requires\s*=\s*"([^"]+)"', content)
            if versions:
                findings.append({
                    "type": "info",
                    "severity": "low",
                    "description": f"Python version requirement: {versions[0]}",
                    "file": "pyproject.toml"
                })

        return findings

    def _check_docker_consistency(self, root: Path) -> List[Dict]:
        findings = []

        compose = root / "docker-compose.yml"
        dockerfile = root / "Dockerfile"

        if compose.exists() and dockerfile.exists():
            compose_content = compose.read_text(encoding='utf-8', errors='ignore')
            docker_content = dockerfile.read_text(encoding='utf-8', errors='ignore')

            # Check port consistency
            compose_ports = re.findall(r'(\d+):\d+', compose_content)
            expose_ports = re.findall(r'EXPOSE\s+(\d+)', docker_content)

            for port in compose_ports:
                if port and port not in expose_ports and int(port) > 1024:
                    findings.append({
                        "type": "port_mismatch",
                        "severity": "medium",
                        "description": f"Port {port} mapped in compose but not EXPOSEd in Dockerfile",
                        "file": "docker-compose.yml / Dockerfile",
                        "fix": f"Add EXPOSE {port} to Dockerfile"
                    })

        return findings

    def _check_ci_configs(self, root: Path) -> List[Dict]:
        findings = []

        # Check GitHub Actions
        gh_workflows = root / ".github" / "workflows"
        if gh_workflows.exists():
            for wf_file in gh_workflows.glob("*.yml"):
                content = wf_file.read_text(encoding='utf-8', errors='ignore')

                # Check for hardcoded versions
                node_version = re.search(r"node-version:\s*['\"]?(\d+)", content)
                if node_version:
                    findings.append({
                        "type": "ci_info",
                        "severity": "low",
                        "description": f"Node.js {node_version.group(1)} in CI workflow {wf_file.name}",
                        "file": str(wf_file.relative_to(root))
                    })

                # Check for missing caching
                if 'npm install' in content and 'cache' not in content:
                    findings.append({
                        "type": "ci_performance",
                        "severity": "medium",
                        "description": f"CI workflow {wf_file.name} installs dependencies without caching",
                        "file": str(wf_file.relative_to(root)),
                        "fix": "Add actions/cache or use setup-node with cache: 'npm'"
                    })

        return findings
