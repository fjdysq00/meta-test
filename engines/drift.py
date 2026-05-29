"""
Meta-Test v2.0 APEX - INNOVATION 6: Architectural Drift Detector
NOBODY ELSE HAS THIS.

Compares documented architecture (CLAUDE.md, README, ADRs) against
ACTUAL codebase structure. Finds where implementation drifted from intent.
"""

import re
from typing import Dict, List, Tuple
from dataclasses import dataclass

@dataclass
class DriftFinding:
    drift_type: str  # "outdated_doc", "undocumented_exception", "contradiction"
    severity: str  # "low", "medium", "high", "critical"
    documented: str
    actual: str
    file_path: str
    recommendation: str


class ArchitecturalDriftDetector:
    """
    Compares documented architecture vs actual implementation.
    NO OTHER SKILL HAS THIS.

    Detects:
    - Outdated docs (code changed, docs didn't)
    - Undocumented exceptions (code does something docs don't mention)
    - Direct contradictions (code does opposite of what docs say)
    """

    def detect_drift(self, docs: Dict[str, str], code: Dict[str, str]) -> List[DriftFinding]:
        """Compare documentation against code."""
        findings = []

        all_docs = "\n".join(docs.values())
        all_code = "\n".join(code.values())

        # 1. Check import/routing claims
        # Docs say "all DB access through repository pattern"
        repo_claims = re.findall(r'(?:all|every).*?(?:database|db|data).*?(?:through|via|using).*?(?:repository|repo|dao)', all_docs, re.IGNORECASE)
        if repo_claims:
            # Check for direct DB access outside repositories
            direct_db = re.findall(r'(?:SELECT|INSERT|UPDATE|DELETE|execute|query)\s*\(', all_code, re.IGNORECASE)
            non_repo_files = []
            for f_path, content in code.items():
                if 'repo' not in f_path.lower() and 'dao' not in f_path.lower():
                    if re.search(r'(?:SELECT|INSERT|UPDATE|DELETE|execute|query)\s*\(', content, re.IGNORECASE):
                        non_repo_files.append(f_path)

            if non_repo_files:
                findings.append(DriftFinding(
                    drift_type="contradiction",
                    severity="high",
                    documented="All database access goes through repository pattern",
                    actual=f"Direct SQL in {len(non_repo_files)} non-repository files",
                    file_path=", ".join(non_repo_files[:3]),
                    recommendation="Move DB queries to repository layer OR update docs"
                ))

        # 2. Check naming convention claims
        naming_claims = re.findall(r'(?:use|follow|prefer|standard).*?(snake_case|camelCase|PascalCase|kebab-case)', all_docs, re.IGNORECASE)
        if naming_claims:
            claimed_style = naming_claims[0].lower()
            violations = []

            for f_path, content in code.items():
                if 'snake' in claimed_style:
                    camel = re.findall(r'\b[a-z]+[A-Z][a-z]+\b', content)
                    if len(camel) > 5:
                        violations.append(f_path)
                elif 'camel' in claimed_style:
                    snake = re.findall(r'\b[a-z]+_[a-z]+\b', content)
                    if len(snake) > 10:
                        violations.append(f_path)

            if violations:
                findings.append(DriftFinding(
                    drift_type="contradiction",
                    severity="medium",
                    documented=f"Naming convention: {claimed_style}",
                    actual=f"Inconsistent naming in {len(violations)} files",
                    file_path=", ".join(violations[:3]),
                    recommendation=f"Enforce {claimed_style} naming OR update convention docs"
                ))

        # 3. Check architecture pattern claims
        arch_claims = re.findall(r'(?:architecture|pattern|structure).*?(MVC|microservice|monolith|clean.?architecture|hexagonal|event.?driven)', all_docs, re.IGNORECASE)
        if arch_claims:
            claimed_arch = arch_claims[0].lower()
            # Verify against actual structure
            arch_indicators = {
                "mvc": ["model", "view", "controller"],
                "microservice": ["service", "api", "gateway"],
                "clean": ["domain", "usecase", "entity", "repository"],
                "event": ["event", "handler", "listener", "bus"]
            }

            if claimed_arch in arch_indicators:
                indicators = arch_indicators[claimed_arch]
                found = sum(1 for i in indicators if any(i in f.lower() for f in code.keys()))
                if found < len(indicators) * 0.5:
                    findings.append(DriftFinding(
                        drift_type="outdated_doc",
                        severity="medium",
                        documented=f"Architecture: {claimed_arch}",
                        actual=f"Only {found}/{len(indicators)} expected directories present",
                        file_path="(project structure)",
                        recommendation="Update architecture docs to reflect actual structure"
                    ))

        # 4. Check for claimed but missing features
        feature_claims = re.findall(r'(?:support|implement|provide|feature|capability).*?(?:authentication|authorization|logging|caching|validation|error.?handling|rate.?limiting)', all_docs, re.IGNORECASE)
        for claim in feature_claims:
            feature = claim.split()[-1].lower()
            code_has = feature in all_code.lower() or any(
                kw in all_code.lower()
                for kw in [feature[:4]]
            )
            if not code_has:
                findings.append(DriftFinding(
                    drift_type="outdated_doc",
                    severity="high",
                    documented=f"Feature claimed: {feature}",
                    actual=f"No implementation found in codebase",
                    file_path="(not found)",
                    recommendation=f"Implement {feature} OR remove claim from docs"
                ))

        # 5. Check for undocumented dependencies
        code_imports = set()
        for content in code.values():
            for match in re.finditer(r'(?:import|require|from)\s+(\S+)', content):
                imp = match.group(1).split('.')[0]
                if len(imp) > 2 and not imp.startswith('.'):
                    code_imports.add(imp)

        doc_deps = set()
        for match in re.finditer(r'\b(\w+(?:\.\w+)+)\b', all_docs):
            doc_deps.add(match.group(1).split('.')[0])

        undocumented = code_imports - doc_deps
        significant = [d for d in undocumented if len(d) > 3 and d not in ('os', 'sys', 're', 'json', 'math', 'time', 'path')]

        if len(significant) > 5:
            findings.append(DriftFinding(
                drift_type="undocumented_exception",
                severity="low",
                documented="(not mentioned)",
                actual=f"{len(significant)} undocumented major dependencies",
                file_path=", ".join(list(significant)[:5]),
                recommendation="Document key dependencies in README or architecture docs"
            ))

        if not findings:
            findings.append(DriftFinding(
                drift_type="outdated_doc",
                severity="low",
                documented="(good alignment)",
                actual="Documentation and code appear aligned",
                file_path="(none)",
                recommendation="No action needed - architecture docs match implementation"
            ))

        return findings

    def score(self, docs: Dict[str, str], code: Dict[str, str]) -> Dict[str, float]:
        findings = self.detect_drift(docs, code)
        sev_scores = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for f in findings:
            sev_scores[f.severity] = sev_scores.get(f.severity, 0) + 1

        penalty = sev_scores["critical"] * 30 + sev_scores["high"] * 20 + sev_scores["medium"] * 10 + sev_scores["low"] * 2

        return {
            "architectural_drift": max(0, 100 - penalty),
            "docs_code_alignment": max(0, 100 - penalty),
            "drift_findings": len(findings),
            "critical_drifts": sev_scores["critical"] + sev_scores["high"]
        }
