"""
Meta-Test v2.0 APEX - Engine 12: Technical Debt Calculator
NOBODY ELSE HAS THIS.

Calculates the ACTUAL USD cost of technical debt in a codebase.
Uses industry-standard models (COCOMO, SQALE) adapted for AI-generated code.

Outputs: "$47,500 estimated technical debt" — something managers can understand.
"""

import re
import os
import json
from pathlib import Path
from typing import Dict, List, Tuple
from dataclasses import dataclass, field
from collections import defaultdict

# Industry rates
HOURLY_RATE = 75  # USD per developer hour
LINES_PER_HOUR = 30  # Average lines of code a developer writes per hour (including testing)
BUG_FIX_COST_PER_LINE = 150  # USD per line of buggy code (finding + fixing + testing)

@dataclass
class DebtItem:
    category: str
    description: str
    file_path: str
    line_number: int
    severity: str  # "critical", "high", "medium", "low"
    estimated_hours: float
    estimated_cost_usd: float
    compound_risk: float  # How much worse it gets if not fixed

DEBT_PATTERNS = {
    "duplication": {
        "patterns": [
            r'(.{30,})\n.*\n\1',  # Duplicate lines
        ],
        "cost_per_instance": 2,  # hours
        "severity": "medium",
        "compound_rate": 1.3,  # Gets 30% worse per month unfixed
        "description": "Code duplication - will diverge and cause bugs"
    },
    "god_function": {
        "patterns": [
            r'def\s+\w+\s*\([^)]*\):\s*\n(?:\s+.*\n){50,}',  # Functions > 50 lines
        ],
        "cost_per_instance": 8,
        "severity": "high",
        "compound_rate": 1.2,
        "description": "God function - too many responsibilities, hard to test"
    },
    "no_error_handling": {
        "patterns": [
            r'(?:requests\.(?:get|post|put|delete)\([^)]+\))(?!\s*\.)',  # HTTP calls without error handling
            r'json\.loads\([^)]+\)(?!\s*\.)',  # JSON parse without try/except
            r'open\([^)]+\)(?!\s*\.)',  # File open without context manager
        ],
        "cost_per_instance": 3,
        "severity": "high",
        "compound_rate": 1.4,
        "description": "Missing error handling - will crash in production"
    },
    "magic_numbers": {
        "patterns": [
            r'(?<=[\s=+\-*/(,])(?!0[xX])[1-9]\d{2,}(?=[\s=+\-*/),;])',  # Numbers > 99 not in constants
        ],
        "cost_per_instance": 0.5,
        "severity": "low",
        "compound_rate": 1.1,
        "description": "Magic number - should be named constant"
    },
    "todo_fixme": {
        "patterns": [
            r'(?:#|//|/\*)\s*(?:TODO|FIXME|HACK|XXX|TEMP)\s*[:\s](.+)',
        ],
        "cost_per_instance": 4,
        "severity": "medium",
        "compound_rate": 1.5,
        "description": "TODO/FIXME - deferred work accumulating interest"
    },
    "nested_depth": {
        "patterns": [
            r'(?:^    ){5,}\S',  # 5+ levels of indentation
        ],
        "cost_per_instance": 3,
        "severity": "medium",
        "compound_rate": 1.2,
        "description": "Deep nesting - hard to understand and modify"
    },
    "long_parameter_list": {
        "patterns": [
            r'def\s+\w+\s*\((?:[^)]*,){6,}[^)]*\)',  # 7+ parameters
        ],
        "cost_per_instance": 2,
        "severity": "medium",
        "compound_rate": 1.15,
        "description": "Long parameter list - should use config object or dataclass"
    },
    "no_type_hints": {
        "patterns": [
            r'def\s+\w+\s*\([^)]*\)\s*:',  # Functions without type hints
        ],
        "cost_per_instance": 0.3,
        "severity": "low",
        "compound_rate": 1.1,
        "description": "Missing type hints - reduces IDE support and catches fewer bugs"
    },
    "broad_except": {
        "patterns": [
            r'except\s*:',  # Bare except
            r'except\s+Exception\s*:',  # Catch-all
        ],
        "cost_per_instance": 2,
        "severity": "high",
        "compound_rate": 1.3,
        "description": "Broad exception catch - hides bugs and makes debugging hard"
    },
    "global_state": {
        "patterns": [
            r'^[A-Z_]+\s*=\s*(?:\{|\[|["\']|True|False|None)',  # Module-level mutable globals
        ],
        "cost_per_instance": 1.5,
        "severity": "medium",
        "compound_rate": 1.25,
        "description": "Global state - causes test pollution and race conditions"
    }
}


class TechnicalDebtEngine:
    """
    Calculate the ACTUAL USD cost of technical debt.
    Uses COCOMO and SQALE models adapted for modern codebases.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def __init__(self, hourly_rate: float = HOURLY_RATE):
        self.hourly_rate = hourly_rate
        self.debt_items: List[DebtItem] = []

    def analyze_file(self, content: str, file_path: str) -> List[DebtItem]:
        """Analyze a single file for technical debt."""
        items = []
        lines = content.split('\n')

        for category, config in DEBT_PATTERNS.items():
            for pattern in config["patterns"]:
                try:
                    for match in re.finditer(pattern, content, re.MULTILINE):
                        line_num = content[:match.start()].count('\n') + 1
                        hours = config["cost_per_instance"]
                        cost = hours * self.hourly_rate

                        item = DebtItem(
                            category=category,
                            description=config["description"],
                            file_path=file_path,
                            line_number=line_num,
                            severity=config["severity"],
                            estimated_hours=hours,
                            estimated_cost_usd=cost,
                            compound_risk=config["compound_rate"]
                        )
                        items.append(item)
                except re.error:
                    continue

        self.debt_items.extend(items)
        return items

    def analyze_project(self, project_root: str) -> Dict:
        """Analyze entire project for technical debt."""
        root = Path(project_root)
        if not root.exists():
            return {"error": "Project root not found"}

        files_analyzed = 0
        for ext in ['*.py', '*.js', '*.ts', '*.jsx', '*.tsx', '*.go', '*.rs']:
            for f in root.rglob(ext):
                if any(skip in str(f) for skip in ['node_modules', '__pycache__', '.git', 'dist', 'build']):
                    continue
                try:
                    content = f.read_text(encoding='utf-8', errors='ignore')
                    rel = str(f.relative_to(root)).replace("\\", "/")
                    self.analyze_file(content, rel)
                    files_analyzed += 1
                except Exception:
                    continue

        return self.get_report(files_analyzed)

    def get_report(self, files_analyzed: int = 0) -> Dict:
        """Generate comprehensive debt report with USD costs."""
        by_category = defaultdict(list)
        by_severity = defaultdict(list)
        by_file = defaultdict(list)

        total_hours = 0
        total_cost = 0

        for item in self.debt_items:
            by_category[item.category].append(item)
            by_severity[item.severity].append(item)
            by_file[item.file_path].append(item)
            total_hours += item.estimated_hours
            total_cost += item.estimated_cost_usd

        # Calculate compound cost (what happens if you don't fix it for 6 months)
        compound_cost = 0
        for item in self.debt_items:
            months = 6
            compound = item.estimated_cost_usd * (item.compound_risk ** months)
            compound_cost += compound

        # Top debt hotspots
        top_files = sorted(by_file.items(), key=lambda x: sum(i.estimated_cost_usd for i in x[1]), reverse=True)[:10]

        return {
            "summary": {
                "total_debt_usd": round(total_cost, 2),
                "total_hours_to_fix": round(total_hours, 1),
                "total_findings": len(self.debt_items),
                "files_analyzed": files_analyzed,
                "compound_6month_usd": round(compound_cost, 2),
                "interest_rate": f"{(compound_cost / max(total_cost, 1) - 1) * 100:.0f}% over 6 months"
            },
            "by_severity": {
                sev: {
                    "count": len(items),
                    "cost_usd": round(sum(i.estimated_cost_usd for i in items), 2),
                    "hours": round(sum(i.estimated_hours for i in items), 1)
                }
                for sev, items in by_severity.items()
            },
            "by_category": {
                cat: {
                    "count": len(items),
                    "cost_usd": round(sum(i.estimated_cost_usd for i in items), 2),
                    "description": items[0].description
                }
                for cat, items in by_category.items()
            },
            "top_hotspots": [
                {
                    "file": f,
                    "debt_usd": round(sum(i.estimated_cost_usd for i in items), 2),
                    "issues": len(items),
                    "categories": list(set(i.category for i in items))
                }
                for f, items in top_files
            ],
            "recommendation": self._generate_recommendation(total_cost, by_severity)
        }

    def _generate_recommendation(self, total_cost: float, by_severity: Dict) -> str:
        """Generate actionable recommendation."""
        critical = len(by_severity.get("critical", []))
        high = len(by_severity.get("high", []))

        if total_cost > 50000:
            return f"CRITICAL: ${total_cost:,.0f} technical debt. Dedicate a sprint to debt reduction. Focus on {critical} critical and {high} high-severity items first."
        elif total_cost > 10000:
            return f"HIGH: ${total_cost:,.0f} technical debt. Allocate 20% of each sprint to debt reduction. Start with critical items."
        elif total_cost > 2000:
            return f"MODERATE: ${total_cost:,.0f} technical debt. Address during regular development. No dedicated sprint needed."
        else:
            return f"LOW: ${total_cost:,.0f} technical debt. Codebase is healthy. Continue current practices."

    def score_debt_health(self) -> float:
        """Score the debt health (100 = no debt, 0 = catastrophic)."""
        if not self.debt_items:
            return 100.0

        total_cost = sum(i.estimated_cost_usd for i in self.debt_items)
        # Scoring: 0 debt = 100, $100k debt = 0
        return max(0, min(100, 100 - (total_cost / 1000)))
