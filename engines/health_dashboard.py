"""
Meta-Test v2.0 APEX - Engine: Codebase Health Dashboard
Aggregates outputs from ALL engines into one unified health report.

This is the META-ENGINE that ties everything together.
NOBODY ELSE HAS ANYTHING REMOTELY SIMILAR.
"""

import json
from datetime import datetime, timezone
from typing import Dict, List, Optional
from pathlib import Path

class HealthDashboardEngine:
    """
    Aggregate all engine outputs into a unified health dashboard.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    ENGINE_CATEGORIES = {
        "code_quality": {
            "engines": ["refactoring", "pattern_detector", "dead_code", "cognitive_load", "wisdom"],
            "weight": 1.2,
            "description": "Code quality and maintainability"
        },
        "security": {
            "engines": ["security", "container_security", "env_validator", "license_compliance", "concurrency"],
            "weight": 1.3,
            "description": "Security vulnerabilities and compliance"
        },
        "testing": {
            "engines": ["test_prioritizer", "predictive_bug", "anti_hallucination"],
            "weight": 1.1,
            "description": "Testing coverage and quality"
        },
        "performance": {
            "engines": ["performance", "db_optimizer", "optimizer"],
            "weight": 1.0,
            "description": "Performance optimization"
        },
        "architecture": {
            "engines": ["code_dna", "drift", "knowledge", "api_contract"],
            "weight": 1.0,
            "description": "Architecture and design"
        },
        "devops": {
            "engines": ["container_security", "git_quality", "changelog", "logging_checker"],
            "weight": 0.9,
            "description": "DevOps and operations readiness"
        },
        "accessibility": {
            "engines": ["accessibility", "i18n"],
            "weight": 0.8,
            "description": "Accessibility and internationalization"
        },
        "documentation": {
            "engines": ["doc_completeness", "docgen"],
            "weight": 0.8,
            "description": "Documentation coverage"
        },
        "type_safety": {
            "engines": ["type_safety"],
            "weight": 1.0,
            "description": "Type safety and correctness"
        }
    }

    def generate_report(self, engine_results: Dict[str, Dict]) -> Dict:
        """Generate unified health report from all engine results."""

        category_scores = {}
        all_findings = []

        for category, config in self.ENGINE_CATEGORIES.items():
            scores = []
            for engine_name in config["engines"]:
                if engine_name in engine_results:
                    result = engine_results[engine_name]
                    # Extract score from engine result
                    score = self._extract_score(result)
                    if score is not None:
                        scores.append(score)

                    # Collect findings
                    findings = result.get("findings", result.get("violations_detail", []))
                    for f in findings[:5]:
                        f["engine"] = engine_name
                        f["category"] = category
                        all_findings.append(f)

            if scores:
                category_scores[category] = {
                    "score": round(sum(scores) / len(scores), 1),
                    "engines_used": len(scores),
                    "weight": config["weight"],
                    "description": config["description"]
                }

        # Calculate overall health score
        if category_scores:
            weighted_sum = sum(
                cs["score"] * cs["weight"]
                for cs in category_scores.values()
            )
            total_weight = sum(cs["weight"] for cs in category_scores.values())
            overall_score = round(weighted_sum / total_weight, 1) if total_weight > 0 else 0
        else:
            overall_score = 0

        # Grade
        grade = self._score_to_grade(overall_score)

        # Top issues
        critical = [f for f in all_findings if f.get("severity") == "critical"]
        high = [f for f in all_findings if f.get("severity") == "high"]

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "overall_score": overall_score,
            "grade": grade,
            "category_scores": category_scores,
            "total_findings": len(all_findings),
            "critical_issues": len(critical),
            "high_issues": len(high),
            "top_issues": (critical + high)[:10],
            "engines_run": sum(cs["engines_used"] for cs in category_scores.values()),
            "recommendations": self._generate_recommendations(category_scores, critical, high)
        }

    def _extract_score(self, result: Dict) -> Optional[float]:
        """Extract a 0-100 score from any engine result."""
        # Try common score field names
        for field in [
            "score", "overall_score", "compliance_score", "quality_score",
            "security_score", "health_score", "wisdom_score", "concurrency_score",
            "query_score", "i18n_readiness_score", "logging_score", "env_score",
            "documentation_coverage", "type_safety_score", "refactoring_score",
            "coverage_score", "config_score", "readability_score", "code_score",
            "wcag_score", "compliance_level"
        ]:
            if field in result:
                val = result[field]
                if isinstance(val, (int, float)):
                    return float(val)
                elif isinstance(val, str):
                    # Try to parse grade
                    grade_map = {"A+": 98, "A": 95, "A-": 90, "B+": 87, "B": 83, "B-": 80, "C+": 77, "C": 73, "C-": 70, "D": 60, "F": 40}
                    if val in grade_map:
                        return grade_map[val]

        # Try nested
        if "results" in result and isinstance(result["results"], dict):
            return self._extract_score(result["results"])

        # Calculate from findings count
        findings = result.get("findings", [])
        critical = sum(1 for f in findings if f.get("severity") == "critical")
        high = sum(1 for f in findings if f.get("severity") == "high")
        if findings:
            return max(0, 100 - critical * 15 - high * 8)

        return None

    def _score_to_grade(self, score: float) -> str:
        """Convert numeric score to letter grade."""
        if score >= 97: return "A+"
        elif score >= 93: return "A"
        elif score >= 90: return "A-"
        elif score >= 87: return "B+"
        elif score >= 83: return "B"
        elif score >= 80: return "B-"
        elif score >= 77: return "C+"
        elif score >= 73: return "C"
        elif score >= 70: return "C-"
        elif score >= 60: return "D"
        else: return "F"

    def _generate_recommendations(self, categories: Dict, critical: List, high: List) -> List[str]:
        """Generate actionable recommendations."""
        recs = []

        # Find worst category
        if categories:
            worst = min(categories.items(), key=lambda x: x[1]["score"])
            if worst[1]["score"] < 70:
                recs.append(f"PRIORITY: Improve {worst[0]} (score: {worst[1]['score']}) - {worst[1]['description']}")

        if critical:
            recs.append(f"URGENT: Fix {len(critical)} critical issues immediately")
        if high:
            recs.append(f"HIGH: Address {len(high)} high-severity issues in this sprint")

        if not recs:
            recs.append("Good health! Focus on gradual improvement in lowest-scoring categories.")

        return recs

    def format_report(self, report: Dict) -> str:
        """Format report as readable text."""
        lines = [
            "=" * 60,
            f"CODEBASE HEALTH DASHBOARD",
            f"Generated: {report['timestamp']}",
            "=" * 60,
            "",
            f"  OVERALL: {report['overall_score']}/100  Grade: {report['grade']}",
            "",
            "  CATEGORY BREAKDOWN:",
        ]

        for cat, data in sorted(report["category_scores"].items(), key=lambda x: x[1]["score"]):
            bar = "=" * int(data["score"] / 5)
            lines.append(f"    {cat:20s} [{bar:20s}] {data['score']:5.1f}/100")

        lines.extend([
            "",
            f"  FINDINGS: {report['total_findings']} total, {report['critical_issues']} critical, {report['high_issues']} high",
            "",
            "  RECOMMENDATIONS:"
        ])

        for rec in report["recommendations"]:
            lines.append(f"    - {rec}")

        lines.extend(["", "=" * 60])
        return "\n".join(lines)
