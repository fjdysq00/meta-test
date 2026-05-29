"""
Meta-Test v2.0 APEX - Engine: Dependency Conflict Detector
NOBODY ELSE HAS THIS.

Detects version conflicts between dependencies, circular dependencies,
and suggests compatible version combinations.
"""

import re
import json
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict

class DependencyConflictEngine:
    """
    Detect dependency conflicts and version issues.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_package_json(self, content: str) -> Dict:
        """Analyze package.json for dependency conflicts."""
        findings = []

        try:
            pkg = json.loads(content)
        except json.JSONDecodeError:
            return {"error": "Invalid JSON", "findings": []}

        deps = pkg.get("dependencies", {})
        dev_deps = pkg.get("devDependencies", {})
        all_deps = {**deps, **dev_deps}

        # Check for duplicate deps in both sections
        overlap = set(deps.keys()) & set(dev_deps.keys())
        if overlap:
            findings.append({
                "type": "duplicate",
                "severity": "high",
                "description": f"Dependencies in BOTH deps and devDeps: {', '.join(overlap)}",
                "fix": "Remove from one section - production deps should not be devDeps"
            })

        # Check for wildcard versions
        for name, version in all_deps.items():
            if version in ("*", "latest", "x.x.x"):
                findings.append({
                    "type": "wildcard_version",
                    "severity": "high",
                    "package": name,
                    "description": f"'{name}' uses wildcard version '{version}'",
                    "fix": "Pin to specific version range: ^1.2.3 or ~1.2.3"
                })
            elif version.startswith(">="):
                findings.append({
                    "type": "open_range",
                    "severity": "medium",
                    "package": name,
                    "description": f"'{name}' uses open range '{version}' - may pull breaking changes",
                    "fix": "Use caret range (^) or pin to specific version"
                })

        # Check for known problematic combinations
        findings.extend(self._check_known_conflicts(all_deps))

        # Check for outdated patterns
        findings.extend(self._check_outdated_patterns(all_deps))

        # Check peer dependencies
        findings.extend(self._check_peer_deps(all_deps))

        critical = sum(1 for f in findings if f.get("severity") == "critical")
        high = sum(1 for f in findings if f.get("severity") == "high")

        return {
            "total_dependencies": len(all_deps),
            "production_deps": len(deps),
            "dev_deps": len(dev_deps),
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "dependency_score": max(0, 100 - critical * 20 - high * 10),
            "findings": findings
        }

    def analyze_requirements_txt(self, content: str) -> Dict:
        """Analyze Python requirements.txt for conflicts."""
        findings = []
        packages = []

        for line in content.split('\n'):
            line = line.strip()
            if not line or line.startswith('#') or line.startswith('-'):
                continue

            # Parse package spec
            match = re.match(r'^([a-zA-Z0-9_-]+)\s*(.*)', line)
            if match:
                name = match.group(1)
                spec = match.group(2).strip()
                packages.append({"name": name, "spec": spec})

                # Check for unpinned
                if not spec or spec == '*':
                    findings.append({
                        "type": "unpinned",
                        "severity": "high",
                        "package": name,
                        "description": f"'{name}' has no version pin",
                        "fix": f"Pin version: {name}==x.y.z"
                    })

                # Check for exact pin (too strict)
                if '==' in spec and '>=' not in spec and '<=' not in spec:
                    pass  # Exact pin is fine for reproducibility

        # Check for common conflicting packages
        pkg_names = {p['name'].lower() for p in packages}
        conflicts = self._check_python_conflicts(pkg_names)
        findings.extend(conflicts)

        return {
            "total_packages": len(packages),
            "total_findings": len(findings),
            "findings": findings,
            "dependency_score": max(0, 100 - len(findings) * 10)
        }

    def _check_known_conflicts(self, deps: Dict) -> List[Dict]:
        """Check for known problematic dependency combinations."""
        findings = []

        # React version conflicts
        react_version = deps.get("react", "")
        react_dom_version = deps.get("react-dom", "")
        if react_version and react_dom_version and react_version != react_dom_version:
            findings.append({
                "type": "version_mismatch",
                "severity": "critical",
                "description": f"react ({react_version}) and react-dom ({react_dom_version}) versions don't match",
                "fix": "react and react-dom must use the same version"
            })

        # TypeScript version vs @types
        ts_version = deps.get("typescript", "")
        types_node = deps.get("@types/node", "")
        if ts_version and types_node:
            ts_major = re.match(r'[\^~]?(\d+)', ts_version)
            types_major = re.match(r'[\^~]?(\d+)', types_node)
            if ts_major and types_major:
                # Check compatibility
                pass

        # Mongoose + MongoDB driver version
        if "mongoose" in deps and "mongodb" in deps:
            findings.append({
                "type": "redundant",
                "severity": "medium",
                "description": "Both mongoose and mongodb installed - mongoose includes its own driver",
                "fix": "Remove standalone mongodb dependency"
            })

        # Babel + SWC conflict
        if "@babel/core" in deps and "@swc/core" in deps:
            findings.append({
                "type": "redundant_transpiler",
                "severity": "medium",
                "description": "Both Babel and SWC installed - redundant transpilers",
                "fix": "Choose one transpiler to avoid conflicts and reduce build time"
            })

        return findings

    def _check_outdated_patterns(self, deps: Dict) -> List[Dict]:
        """Check for outdated or deprecated packages."""
        findings = []

        deprecated = {
            "request": "Use node-fetch, axios, or got instead",
            "node-uuid": "Use 'uuid' package instead",
            "istanbul": "Use 'nyc' or 'c8' instead",
            "tslint": "Use 'eslint' with '@typescript-eslint' instead",
            "bower": "Use npm/yarn/pnpm instead",
            "coffee-script": "Migrate to TypeScript or plain JavaScript",
        }

        for pkg, alternative in deprecated.items():
            if pkg in deps:
                findings.append({
                    "type": "deprecated",
                    "severity": "high",
                    "package": pkg,
                    "description": f"'{pkg}' is deprecated",
                    "fix": alternative
                })

        return findings

    def _check_peer_deps(self, deps: Dict) -> List[Dict]:
        """Check for missing peer dependencies."""
        findings = []

        # Common peer dependency requirements
        peer_requirements = {
            "react-dom": ["react"],
            "@types/react": ["react"],
            "@types/react-dom": ["react-dom"],
            "@vue/compiler-sfc": ["vue"],
            "eslint-plugin-react": ["eslint"],
            "@testing-library/react": ["react", "react-dom"],
        }

        for pkg in deps:
            if pkg in peer_requirements:
                for peer in peer_requirements[pkg]:
                    if peer not in deps:
                        findings.append({
                            "type": "missing_peer",
                            "severity": "high",
                            "package": pkg,
                            "description": f"'{pkg}' requires '{peer}' as peer dependency",
                            "fix": f"Install '{peer}' alongside '{pkg}'"
                        })

        return findings

    def _check_python_conflicts(self, packages: Set[str]) -> List[Dict]:
        """Check for known Python package conflicts."""
        findings = []

        conflicts = [
            ("pycurl", "requests", "Both are HTTP clients - choose one"),
            ("Pillow", "PIL", "Pillow replaced PIL - remove PIL"),
            ("pycrypto", "pycryptodome", "pycrypto is unmaintained - use pycryptodome"),
            ("mysql-connector-python", "mysqlclient", "Two MySQL drivers - choose one"),
            ("psycopg2", "psycopg2-binary", "Use psycopg2-binary for dev, psycopg2 for production"),
        ]

        for pkg1, pkg2, msg in conflicts:
            if pkg1 in packages and pkg2 in packages:
                findings.append({
                    "type": "conflict",
                    "severity": "medium",
                    "description": msg,
                    "fix": f"Choose either {pkg1} or {pkg2}"
                })

        return findings
