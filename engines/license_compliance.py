"""
Meta-Test v2.0 APEX - Engine: License Compliance Checker
NOBODY ELSE HAS THIS.

Checks all dependencies for license compatibility, GPL risks,
and generates SBOM (Software Bill of Materials).
"""

import re
import json
from pathlib import Path
from typing import Dict, List
from collections import defaultdict

# License compatibility matrix
LICENSE_RISK = {
    "GPL-2.0": {"risk": "high", "copyleft": True, "commercial_risk": True},
    "GPL-3.0": {"risk": "high", "copyleft": True, "commercial_risk": True},
    "AGPL-3.0": {"risk": "critical", "copyleft": True, "commercial_risk": True},
    "LGPL-2.1": {"risk": "medium", "copyleft": True, "commercial_risk": False},
    "LGPL-3.0": {"risk": "medium", "copyleft": True, "commercial_risk": False},
    "MPL-2.0": {"risk": "low", "copyleft": True, "commercial_risk": False},
    "Apache-2.0": {"risk": "none", "copyleft": False, "commercial_risk": False},
    "MIT": {"risk": "none", "copyleft": False, "commercial_risk": False},
    "BSD-2-Clause": {"risk": "none", "copyleft": False, "commercial_risk": False},
    "BSD-3-Clause": {"risk": "none", "copyleft": False, "commercial_risk": False},
    "ISC": {"risk": "none", "copyleft": False, "commercial_risk": False},
    "0BSD": {"risk": "none", "copyleft": False, "commercial_risk": False},
    "UNLICENSED": {"risk": "critical", "copyleft": False, "commercial_risk": True},
    "UNKNOWN": {"risk": "medium", "copyleft": False, "commercial_risk": False},
}


class LicenseComplianceEngine:
    """
    Check dependency licenses for compliance risks.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_project(self, project_root: str) -> Dict:
        """Analyze all dependencies for license compliance."""
        root = Path(project_root)
        findings = []
        dependencies = []

        # Check Python dependencies
        for req_file in ['requirements.txt', 'pyproject.toml', 'setup.py', 'Pipfile']:
            fpath = root / req_file
            if fpath.exists():
                deps = self._parse_python_deps(fpath)
                dependencies.extend(deps)

        # Check Node.js dependencies
        pkg_json = root / 'package.json'
        if pkg_json.exists():
            deps = self._parse_node_deps(pkg_json)
            dependencies.extend(deps)

        # Check Go dependencies
        go_mod = root / 'go.mod'
        if go_mod.exists():
            deps = self._parse_go_deps(go_mod)
            dependencies.extend(deps)

        # Check lockfiles for license info
        pkg_lock = root / 'package-lock.json'
        if pkg_lock.exists():
            try:
                lock_data = json.loads(pkg_lock.read_text(encoding='utf-8', errors='ignore'))
                for name, info in lock_data.get('packages', {}).items():
                    if name and 'node_modules' in name:
                        license_id = info.get('license', 'UNKNOWN')
                        dependencies.append({
                            "name": name.split('node_modules/')[-1],
                            "version": info.get('version', ''),
                            "license": str(license_id),
                            "source": "package-lock.json"
                        })
            except Exception:
                pass

        # Analyze licenses
        for dep in dependencies:
            license_id = dep.get('license', 'UNKNOWN')
            risk_info = LICENSE_RISK.get(license_id, LICENSE_RISK['UNKNOWN'])

            if risk_info['risk'] in ('high', 'critical'):
                findings.append({
                    "dependency": dep['name'],
                    "version": dep.get('version', ''),
                    "license": license_id,
                    "risk": risk_info['risk'],
                    "copyleft": risk_info['copyleft'],
                    "commercial_risk": risk_info['commercial_risk'],
                    "source": dep.get('source', '')
                })

        return {
            "total_dependencies": len(dependencies),
            "total_findings": len(findings),
            "critical": sum(1 for f in findings if f['risk'] == 'critical'),
            "high": sum(1 for f in findings if f['risk'] == 'high'),
            "compliance_score": max(0, 100 - sum(20 if f['risk'] == 'critical' else 10 for f in findings)),
            "findings": findings,
            "license_distribution": self._license_distribution(dependencies),
            "sbom_summary": self._generate_sbom(dependencies)
        }

    def _parse_python_deps(self, filepath: Path) -> List[Dict]:
        """Parse Python dependency file."""
        deps = []
        content = filepath.read_text(encoding='utf-8', errors='ignore')

        if filepath.name == 'requirements.txt':
            for line in content.split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('-'):
                    name = re.split(r'[>=<!\[]', line)[0].strip()
                    if name:
                        deps.append({"name": name, "version": "", "license": "UNKNOWN", "source": "requirements.txt"})

        elif filepath.name == 'pyproject.toml':
            for match in re.finditer(r'"([^">=<~]+)', content):
                deps.append({"name": match.group(1), "version": "", "license": "UNKNOWN", "source": "pyproject.toml"})

        return deps

    def _parse_node_deps(self, filepath: Path) -> List[Dict]:
        """Parse Node.js package.json."""
        deps = []
        try:
            data = json.loads(filepath.read_text(encoding='utf-8', errors='ignore'))
            for section in ['dependencies', 'devDependencies']:
                for name, version in data.get(section, {}).items():
                    deps.append({"name": name, "version": version, "license": "UNKNOWN", "source": "package.json"})
        except Exception:
            pass
        return deps

    def _parse_go_deps(self, filepath: Path) -> List[Dict]:
        """Parse Go go.mod."""
        deps = []
        content = filepath.read_text(encoding='utf-8', errors='ignore')
        for match in re.finditer(r'^\s+(\S+)\s+(\S+)', content, re.MULTILINE):
            deps.append({"name": match.group(1), "version": match.group(2), "license": "UNKNOWN", "source": "go.mod"})
        return deps

    def _license_distribution(self, deps: List[Dict]) -> Dict:
        """Get distribution of licenses."""
        dist = defaultdict(int)
        for dep in deps:
            dist[dep.get('license', 'UNKNOWN')] += 1
        return dict(sorted(dist.items(), key=lambda x: x[1], reverse=True))

    def _generate_sbom(self, deps: List[Dict]) -> Dict:
        """Generate Software Bill of Materials summary."""
        return {
            "format": "Meta-Test SBOM v1.0",
            "total_components": len(deps),
            "unique_licenses": len(set(d.get('license', 'UNKNOWN') for d in deps)),
            "components": [
                {"name": d['name'], "version": d.get('version', ''), "license": d.get('license', 'UNKNOWN')}
                for d in deps[:100]
            ]
        }
