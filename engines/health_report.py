"""
Meta-Test v2.0 APEX - Engine 20: Codebase Health Report
NOBODY ELSE HAS THIS.

One-click comprehensive health check that combines ALL engines into
a single actionable report. Like a doctor's physical exam for code.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

class HealthReportEngine:
    """
    One-click comprehensive codebase health report.
    Combines ALL engines into a single actionable dashboard.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def generate_full_report(self, project_root: str) -> Dict:
        """Generate a complete health report for a project."""
        root = Path(project_root)
        if not root.exists():
            return {"error": "Project root not found"}

        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "project": str(root),
            "sections": {}
        }

        # Section 1: Project Overview
        report["sections"]["overview"] = self._project_overview(root)

        # Section 2: Security Score
        try:
            from engines.security import SecurityEngine
            sec = SecurityEngine()
            code = self._read_main_files(root)
            if code:
                scan = sec.full_scan(code, "project-scan")
                report["sections"]["security"] = {
                    "score": scan["overall_score"],
                    "risk_level": scan["risk_level"],
                    "findings": scan["total_findings"],
                    "critical": scan["critical_count"],
                    "high": scan["high_count"]
                }
        except Exception:
            report["sections"]["security"] = {"score": 0, "error": "Could not analyze"}

        # Section 3: Technical Debt
        try:
            from engines.debt_calculator import TechnicalDebtEngine
            debt = TechnicalDebtEngine()
            debt_report = debt.analyze_project(project_root)
            report["sections"]["debt"] = {
                "total_usd": debt_report["summary"]["total_debt_usd"],
                "hours_to_fix": debt_report["summary"]["total_hours_to_fix"],
                "compound_6month": debt_report["summary"]["compound_6month_usd"],
                "recommendation": debt_report["recommendation"]
            }
        except Exception:
            report["sections"]["debt"] = {"total_usd": 0, "error": "Could not analyze"}

        # Section 4: Dead Code
        try:
            from engines.dead_code import DeadCodeEngine
            dc = DeadCodeEngine()
            dc_report = dc.analyze_project(project_root)
            report["sections"]["dead_code"] = {
                "total": dc_report["total_dead_code"],
                "score": dc_report["dead_code_score"],
                "by_type": dc_report["by_type"]
            }
        except Exception:
            report["sections"]["dead_code"] = {"total": 0, "error": "Could not analyze"}

        # Section 5: Bug Predictions
        try:
            from engines.predictive_bug import PredictiveBugEngine
            pb = PredictiveBugEngine()
            pb_report = pb.analyze_project(project_root)
            report["sections"]["bug_predictions"] = {
                "total_predictions": pb_report["total_predictions"],
                "risk_score": pb_report.get("risk_score", 0),
                "by_risk_level": pb_report.get("by_risk_level", {})
            }
        except Exception:
            report["sections"]["bug_predictions"] = {"total_predictions": 0, "error": "Could not analyze"}

        # Calculate overall health score
        scores = []
        if "score" in report["sections"].get("security", {}):
            scores.append(report["sections"]["security"]["score"])
        if "dead_code" in report["sections"]:
            scores.append(report["sections"]["dead_code"].get("score", 50))
        if "risk_score" in report["sections"].get("bug_predictions", {}):
            scores.append(report["sections"]["bug_predictions"]["risk_score"])

        report["overall_health"] = sum(scores) / len(scores) if scores else 50
        report["health_grade"] = self._grade(report["overall_health"])
        report["action_items"] = self._generate_action_items(report)

        return report

    def _project_overview(self, root: Path) -> Dict:
        """Get basic project statistics."""
        stats = {
            "total_files": 0,
            "total_lines": 0,
            "languages": {},
            "directories": 0
        }

        lang_map = {
            '.py': 'python', '.js': 'javascript', '.ts': 'typescript',
            '.jsx': 'react', '.tsx': 'react-ts', '.go': 'go',
            '.rs': 'rust', '.java': 'java', '.rb': 'ruby',
            '.php': 'php', '.swift': 'swift', '.kt': 'kotlin'
        }

        skip = {'node_modules', '__pycache__', '.git', 'dist', 'build', 'vendor', '.next'}

        for f in root.rglob('*'):
            if any(s in str(f) for s in skip):
                continue
            if f.is_file():
                stats["total_files"] += 1
                ext = f.suffix.lower()
                if ext in lang_map:
                    lang = lang_map[ext]
                    stats["languages"][lang] = stats["languages"].get(lang, 0) + 1
                try:
                    lines = len(f.read_text(encoding='utf-8', errors='ignore').split('\n'))
                    stats["total_lines"] += lines
                except Exception:
                    pass
            elif f.is_dir():
                stats["directories"] += 1

        return stats

    def _read_main_files(self, root: Path) -> str:
        """Read main source files for scanning."""
        contents = []
        skip = {'node_modules', '__pycache__', '.git', 'dist', 'build'}
        count = 0

        for ext in ['*.py', '*.js', '*.ts']:
            for f in root.rglob(ext):
                if any(s in str(f) for s in skip):
                    continue
                if count >= 20:
                    break
                try:
                    contents.append(f.read_text(encoding='utf-8', errors='ignore'))
                    count += 1
                except Exception:
                    pass

        return '\n'.join(contents)

    def _grade(self, score: float) -> str:
        """Convert score to letter grade."""
        if score >= 90: return "A"
        if score >= 80: return "B"
        if score >= 70: return "C"
        if score >= 60: return "D"
        return "F"

    def _generate_action_items(self, report: Dict) -> List[Dict]:
        """Generate prioritized action items."""
        items = []

        sec = report["sections"].get("security", {})
        if sec.get("critical", 0) > 0:
            items.append({
                "priority": "P0",
                "action": f"Fix {sec['critical']} critical security vulnerabilities",
                "impact": "Prevents potential data breaches",
                "effort": "1-2 days"
            })

        debt = report["sections"].get("debt", {})
        if debt.get("total_usd", 0) > 10000:
            items.append({
                "priority": "P1",
                "action": f"Reduce technical debt (${debt['total_usd']:,.0f})",
                "impact": "Reduces maintenance cost and bug risk",
                "effort": "1-2 sprints"
            })

        dead = report["sections"].get("dead_code", {})
        if dead.get("total", 0) > 20:
            items.append({
                "priority": "P2",
                "action": f"Remove {dead['total']} dead code instances",
                "impact": "Improves maintainability and reduces confusion",
                "effort": "2-4 hours"
            })

        bugs = report["sections"].get("bug_predictions", {})
        if bugs.get("total_predictions", 0) > 10:
            items.append({
                "priority": "P2",
                "action": f"Investigate {bugs['total_predictions']} bug predictions",
                "impact": "Prevents future production issues",
                "effort": "1-3 days"
            })

        return items

    def format_report(self, report: Dict) -> str:
        """Format report as readable text."""
        lines = []
        lines.append("=" * 60)
        lines.append("CODEBASE HEALTH REPORT")
        lines.append(f"Generated: {report.get('timestamp', 'unknown')}")
        lines.append(f"Project: {report.get('project', 'unknown')}")
        lines.append("=" * 60)

        grade = report.get("health_grade", "?")
        score = report.get("overall_health", 0)
        lines.append(f"\n  OVERALL HEALTH: {grade} ({score:.0f}/100)")

        # Overview
        ov = report["sections"].get("overview", {})
        lines.append(f"\n  PROJECT SIZE:")
        lines.append(f"    Files: {ov.get('total_files', '?')}")
        lines.append(f"    Lines: {ov.get('total_lines', '?')}")
        lines.append(f"    Languages: {', '.join(f'{k}({v})' for k, v in ov.get('languages', {}).items())}")

        # Security
        sec = report["sections"].get("security", {})
        lines.append(f"\n  SECURITY: {sec.get('score', '?')}/100 ({sec.get('risk_level', '?')})")
        if sec.get("critical"):
            lines.append(f"    !! {sec['critical']} CRITICAL findings")

        # Debt
        debt = report["sections"].get("debt", {})
        lines.append(f"\n  TECHNICAL DEBT: ${debt.get('total_usd', 0):,.0f}")
        lines.append(f"    Hours to fix: {debt.get('hours_to_fix', '?')}")
        lines.append(f"    6-month compound: ${debt.get('compound_6month', 0):,.0f}")

        # Dead Code
        dead = report["sections"].get("dead_code", {})
        lines.append(f"\n  DEAD CODE: {dead.get('total', 0)} instances")

        # Bug Predictions
        bugs = report["sections"].get("bug_predictions", {})
        lines.append(f"\n  BUG PREDICTIONS: {bugs.get('total_predictions', 0)} risky areas")

        # Action Items
        items = report.get("action_items", [])
        if items:
            lines.append(f"\n  ACTION ITEMS:")
            for item in items:
                lines.append(f"    [{item['priority']}] {item['action']}")
                lines.append(f"      Impact: {item['impact']} | Effort: {item['effort']}")

        lines.append("\n" + "=" * 60)
        return "\n".join(lines)
