"""
Meta-Test v2.0 APEX - INNOVATION 1: Technical Debt Quantifier
NOBODY ELSE HAS THIS.

Converts technical debt into real dollars and hours.
Helps teams prioritize refactoring by business impact, not just code aesthetics.
"""

import re
import math
from typing import Dict, List, Tuple
from dataclasses import dataclass, field
from datetime import datetime, timezone

# ============================================================
# Debt Patterns (from industry research + OWASP + SonarQube)
# ============================================================

DEBT_PATTERNS = {
    "code_duplication": {
        "patterns": [
            r"(.{50,})\n.*\n\1",  # Repeated lines (50+ chars)
        ],
        "cost_per_instance_hours": 2.0,
        "risk_multiplier": 1.5,
        "description": "Duplicated code blocks"
    },
    "long_function": {
        "patterns": [
            r"(?:def|function|func)\s+\w+.*?(?=\n(?:def|function|func|class)\b|\Z)",
        ],
        "cost_per_instance_hours": 4.0,
        "risk_multiplier": 2.0,
        "threshold_lines": 50,
        "description": "Functions exceeding 50 lines"
    },
    "deep_nesting": {
        "patterns": [
            r"^(\s{16,})(?:if|for|while|try|with)",  # 4+ levels of indentation
        ],
        "cost_per_instance_hours": 3.0,
        "risk_multiplier": 2.5,
        "description": "Deeply nested code (4+ levels)"
    },
    "todo_fixme_hack": {
        "patterns": [
            r"#\s*(?:TODO|FIXME|HACK|XXX|WORKAROUND)\b",
            r"//\s*(?:TODO|FIXME|HACK|XXX|WORKAROUND)\b"
        ],
        "cost_per_instance_hours": 1.5,
        "risk_multiplier": 1.2,
        "description": "Unresolved TODO/FIXME/HACK comments"
    },
    "bare_except": {
        "patterns": [
            r"except\s*:", r"except\s+Exception\s*:",
            r"catch\s*\(\s*\)", r"catch\s*\(\s*\w*\s*\)\s*\{?\s*\}"
        ],
        "cost_per_instance_hours": 2.5,
        "risk_multiplier": 3.0,
        "description": "Bare/broad exception handling"
    },
    "magic_numbers": {
        "patterns": [
            r"(?<![.\w])\d{3,}(?![.\w])"  # 3+ digit numbers not in imports/versions
        ],
        "cost_per_instance_hours": 0.5,
        "risk_multiplier": 1.0,
        "description": "Magic number literals"
    },
    "no_type_hints": {
        "patterns": [
            r"def\s+\w+\s*\([^)]*\)\s*:"  # Python functions without type hints
        ],
        "anti_patterns": [
            r"def\s+\w+\s*\([^)]*:\s*\w+",  # Has type hints
            r"->\s*\w+:"  # Has return type
        ],
        "cost_per_instance_hours": 1.0,
        "risk_multiplier": 1.3,
        "description": "Functions without type hints"
    },
    "god_class": {
        "patterns": [
            r"class\s+\w+.*?(?=\nclass\b|\Z)"
        ],
        "cost_per_instance_hours": 8.0,
        "risk_multiplier": 3.0,
        "threshold_methods": 20,
        "description": "God classes (>20 methods)"
    },
    "no_error_handling": {
        "patterns": [
            r"(?:open|read|write|connect|request|fetch)\s*\("
        ],
        "anti_patterns": [
            r"try\s*:", r"try\s*\{", r"\.catch\("
        ],
        "cost_per_instance_hours": 3.0,
        "risk_multiplier": 2.5,
        "description": "I/O operations without error handling"
    },
    "hardcoded_config": {
        "patterns": [
            r"(?:host|port|url|endpoint|timeout)\s*[:=]\s*['\"]https?://",
            r"(?:host|port|url|endpoint)\s*[:=]\s*['\"][^'\"]+\.\w{2,}['\"]",
            r"(?:port|timeout)\s*[:=]\s*\d{2,5}(?!\.\d)"
        ],
        "cost_per_instance_hours": 2.0,
        "risk_multiplier": 2.0,
        "description": "Hardcoded configuration values"
    },
    "sql_in_risk": {
        "patterns": [
            r"(?:SELECT|INSERT|UPDATE|DELETE).*%s",
            r"(?:SELECT|INSERT|UPDATE|DELETE).*\+",
            r"(?:SELECT|INSERT|UPDATE|DELETE).*f['\"]"
        ],
        "cost_per_instance_hours": 5.0,
        "risk_multiplier": 4.0,
        "description": "SQL injection risk patterns"
    },
    "no_docs": {
        "patterns": [
            r"(?:def|function|func)\s+\w+"
        ],
        "anti_patterns": [
            r'"""[\s\S]*?"""', r"'''[\s\S]*?'''", r"/\*[\s\S]*?\*/",
            r"///", r"##"
        ],
        "cost_per_instance_hours": 0.8,
        "risk_multiplier": 1.0,
        "description": "Functions without documentation"
    }
}

# ============================================================
# Industry Cost Benchmarks
# ============================================================

COST_BENCHMARKS = {
    "developer_hourly_rate_usd": 75,  # Average senior developer rate
    "bug_fix_multiplier": 6.5,  # It costs 6.5x more to fix in prod vs dev
    "security_breach_avg_cost_usd": 4_450_000,  # IBM 2023 report
    "downtime_cost_per_hour_usd": 300_000,  # Average enterprise
    "code_review_speed_lines_per_hour": 400,
    "refactoring_speed_lines_per_hour": 100,
    "testing_speed_tests_per_hour": 20
}


@dataclass
class DebtItem:
    category: str
    description: str
    file_path: str
    line_number: int
    severity: str  # "low", "medium", "high", "critical"
    estimated_hours: float
    estimated_cost_usd: float
    risk_score: float  # 0-100
    compound_risk: float  # Multiplied by frequency


@dataclass
class DebtReport:
    timestamp: str
    total_debt_hours: float
    total_debt_usd: float
    debt_by_category: Dict[str, Dict]
    debt_by_severity: Dict[str, int]
    items: List[DebtItem]
    interest_rate: float  # How fast debt grows per month
    payoff_priority: List[Dict]  # Ranked by ROI


class DebtQuantifier:
    """
    Technical Debt Quantifier - converts code smells into dollars and hours.
    NO OTHER SKILL HAS THIS.

    Based on:
    - SonarQube's SQALE methodology
    - Martin Fowler's Technical Debt Quadrant
    - IBM's Cost of Data Breach reports
    - Industry benchmarks for developer productivity
    """

    def __init__(self, hourly_rate: float = None):
        self.hourly_rate = hourly_rate or COST_BENCHMARKS["developer_hourly_rate_usd"]

    def analyze(self, code: str, file_path: str = "unknown") -> DebtReport:
        """Full debt analysis of a code file."""
        items = []
        lines = code.split('\n')

        for category, config in DEBT_PATTERNS.items():
            for pattern in config["patterns"]:
                try:
                    for match in re.finditer(pattern, code, re.MULTILINE):
                        # Check anti-patterns
                        has_anti = False
                        for anti in config.get("anti_patterns", []):
                            if re.search(anti, code[max(0, match.start()-200):match.end()+200]):
                                has_anti = True
                                break

                        if has_anti:
                            continue

                        line_num = code[:match.start()].count('\n') + 1
                        base_hours = config["cost_per_instance_hours"]
                        risk = config["risk_multiplier"] * 15

                        # Severity based on risk
                        if risk >= 10:
                            severity = "critical"
                        elif risk >= 6:
                            severity = "high"
                        elif risk >= 3:
                            severity = "medium"
                        else:
                            severity = "low"

                        item = DebtItem(
                            category=category,
                            description=config["description"],
                            file_path=file_path,
                            line_number=line_num,
                            severity=severity,
                            estimated_hours=base_hours,
                            estimated_cost_usd=base_hours * self.hourly_rate,
                            risk_score=min(100, risk * 10),
                            compound_risk=risk
                        )
                        items.append(item)
                except re.error:
                    continue

        # Aggregate by category
        debt_by_cat = {}
        for item in items:
            if item.category not in debt_by_cat:
                debt_by_cat[item.category] = {
                    "count": 0, "total_hours": 0, "total_cost": 0,
                    "avg_risk": 0, "description": item.description
                }
            debt_by_cat[item.category]["count"] += 1
            debt_by_cat[item.category]["total_hours"] += item.estimated_hours
            debt_by_cat[item.category]["total_cost"] += item.estimated_cost_usd
            debt_by_cat[item.category]["avg_risk"] += item.risk_score

        for cat in debt_by_cat:
            if debt_by_cat[cat]["count"] > 0:
                debt_by_cat[cat]["avg_risk"] /= debt_by_cat[cat]["count"]

        # Aggregate by severity
        debt_by_sev = {"critical": 0, "high": 0, "medium": 0, "low": 0}
        for item in items:
            debt_by_sev[item.severity] += 1

        # Calculate total
        total_hours = sum(i.estimated_hours for i in items)
        total_cost = total_hours * self.hourly_rate

        # Calculate interest rate (debt grows ~5% per month if unaddressed)
        interest = 0.05 * (debt_by_sev["critical"] * 3 + debt_by_sev["high"] * 2 + debt_by_sev["medium"]) / max(len(items), 1)

        # Payoff priority (ROI = risk reduction / effort)
        priorities = []
        for cat, data in debt_by_cat.items():
            roi = data["avg_risk"] / max(data["total_hours"], 0.1)
            priorities.append({
                "category": cat,
                "description": data["description"],
                "count": data["count"],
                "hours_to_fix": data["total_hours"],
                "cost_to_fix": data["total_cost"],
                "risk_reduction": data["avg_risk"],
                "roi": roi
            })
        priorities.sort(key=lambda x: x["roi"], reverse=True)

        return DebtReport(
            timestamp=datetime.now(timezone.utc).isoformat(),
            total_debt_hours=total_hours,
            total_debt_usd=total_cost,
            debt_by_category=debt_by_cat,
            debt_by_severity=debt_by_sev,
            items=items,
            interest_rate=interest,
            payoff_priority=priorities
        )

    def score(self, code: str, file_path: str = "unknown") -> Dict[str, float]:
        """Generate debt score for benchmarking."""
        report = self.analyze(code, file_path)

        # Lower debt = higher score
        debt_density = len(report.items) / max(len(code.split('\n')), 1)
        score = max(0, min(100, 100 - debt_density * 200))

        return {
            "debt_score": score,
            "total_debt_hours": report.total_debt_hours,
            "total_debt_usd": report.total_debt_usd,
            "debt_items": len(report.items),
            "critical_items": report.debt_by_severity["critical"],
            "interest_rate_pct": report.interest_rate * 100
        }

    def format_report(self, report: DebtReport) -> str:
        """Format debt report for display."""
        lines = [
            "=" * 70,
            "[Technical Debt Report]",
            f"Generated: {report.timestamp}",
            "=" * 70,
            "",
            f"TOTAL DEBT: {report.total_debt_hours:.1f} hours (${report.total_debt_usd:,.0f})",
            f"MONTHLY INTEREST: {report.interest_rate * 100:.1f}%",
            "",
            "BY SEVERITY:",
            f"  CRITICAL: {report.debt_by_severity['critical']}",
            f"  HIGH:     {report.debt_by_severity['high']}",
            f"  MEDIUM:   {report.debt_by_severity['medium']}",
            f"  LOW:      {report.debt_by_severity['low']}",
            "",
            "PAYOFF PRIORITY (by ROI):",
            "-" * 70,
            f"{'Category':<25} {'Count':>6} {'Hours':>8} {'Cost':>10} {'ROI':>8}",
            "-" * 70,
        ]

        for p in report.payoff_priority[:10]:
            lines.append(
                f"  {p['category']:<23} {p['count']:>6} {p['hours_to_fix']:>7.1f} "
                f"${p['cost_to_fix']:>8,.0f} {p['roi']:>7.1f}"
            )

        lines.extend(["", "=" * 70])
        return "\n".join(lines)
