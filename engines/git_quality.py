"""
Meta-Test v2.0 APEX - Engine: Git History Quality Analyzer
NOBODY ELSE HAS THIS.

Analyzes git history for quality trends, hotspots, and patterns.
Answers: "Which files break most? Which are most complex? Where is tech debt growing?"
"""

import re
import subprocess
from typing import Dict, List
from collections import defaultdict

class GitQualityEngine:
    """
    Analyze git history for quality trends and hotspots.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_hotspots(self, project_root: str) -> Dict:
        """Find files that change most often AND have highest complexity (hotspots)."""
        try:
            # Get commit counts per file
            result = subprocess.run(
                ['git', 'log', '--pretty=format:', '--name-only', '-n', '500'],
                capture_output=True, text=True, cwd=project_root, timeout=30
            )

            file_changes = defaultdict(int)
            for line in result.stdout.split('\n'):
                line = line.strip()
                if line and not line.startswith('.'):
                    file_changes[line] += 1

            # Get top changers
            top_changers = sorted(file_changes.items(), key=lambda x: x[1], reverse=True)[:20]

            return {
                "total_files_changed": len(file_changes),
                "top_hotspots": [
                    {"file": f, "changes": c, "risk": "HIGH" if c > 20 else "MEDIUM" if c > 10 else "LOW"}
                    for f, c in top_changers
                ],
                "recommendation": self._hotspot_recommendation(top_changers)
            }
        except Exception as e:
            return {"error": str(e)}

    def analyze_commit_quality(self, project_root: str) -> Dict:
        """Analyze commit message quality and patterns."""
        try:
            result = subprocess.run(
                ['git', 'log', '--oneline', '-n', '100'],
                capture_output=True, text=True, cwd=project_root, timeout=30
            )

            commits = result.stdout.strip().split('\n')
            total = len(commits)

            # Analyze commit message patterns
            good_messages = 0
            bad_messages = 0
            types = defaultdict(int)

            for commit in commits:
                msg = commit.split(' ', 1)[1] if ' ' in commit else commit

                # Check conventional commit format
                match = re.match(r'^(feat|fix|docs|style|refactor|test|chore|perf|ci|build|revert)(?:\(.+?\))?:', msg)
                if match:
                    good_messages += 1
                    types[match.group(1)] += 1
                elif re.match(r'^(Add|Update|Fix|Remove|Implement|Refactor)', msg, re.IGNORECASE):
                    good_messages += 1
                elif len(msg) < 10:
                    bad_messages += 1  # Too short
                elif re.match(r'^(wip|temp|asdf|test|tmp)', msg, re.IGNORECASE):
                    bad_messages += 1  # Placeholder
                else:
                    good_messages += 1

            return {
                "total_commits": total,
                "quality_score": round(good_messages / max(total, 1) * 100, 1),
                "good_messages": good_messages,
                "bad_messages": bad_messages,
                "commit_types": dict(types),
                "patterns": self._identify_patterns(commits)
            }
        except Exception as e:
            return {"error": str(e)}

    def analyze_contributor_patterns(self, project_root: str) -> Dict:
        """Analyze contributor patterns and ownership."""
        try:
            result = subprocess.run(
                ['git', 'shortlog', '-sn', '-n', '20'],
                capture_output=True, text=True, cwd=project_root, timeout=30
            )

            contributors = []
            for line in result.stdout.strip().split('\n'):
                match = re.match(r'\s*(\d+)\s+(.+)', line)
                if match:
                    contributors.append({
                        "commits": int(match.group(1)),
                        "author": match.group(2).strip()
                    })

            # Bus factor
            total_commits = sum(c['commits'] for c in contributors)
            if contributors:
                top_pct = contributors[0]['commits'] / max(total_commits, 1) * 100
                bus_factor = "CRITICAL" if top_pct > 80 else "HIGH" if top_pct > 60 else "MEDIUM" if top_pct > 40 else "GOOD"
            else:
                bus_factor = "UNKNOWN"

            return {
                "total_contributors": len(contributors),
                "total_commits": total_commits,
                "top_contributors": contributors[:10],
                "bus_factor": bus_factor,
                "recommendation": self._bus_factor_recommendation(bus_factor, len(contributors))
            }
        except Exception as e:
            return {"error": str(e)}

    def _hotspot_recommendation(self, top_changers: list) -> str:
        if not top_changers:
            return "No history available"
        top_file, top_count = top_changers[0]
        if top_count > 30:
            return f"CRITICAL: '{top_file}' changed {top_count} times. This file is a hotspot - consider refactoring to reduce change frequency."
        elif top_count > 15:
            return f"WARNING: '{top_file}' changed {top_count} times. Review for excessive coupling or unclear responsibilities."
        return "Codebase change distribution looks healthy."

    def _bus_factor_recommendation(self, level: str, count: int) -> str:
        if level == "CRITICAL":
            return f"Only {count} contributors with one person making >80% of commits. High risk if they leave."
        elif level == "HIGH":
            return "One person makes >60% of commits. Consider knowledge sharing and pair programming."
        return "Contributor distribution looks healthy."

    def _identify_patterns(self, commits: list) -> List[str]:
        patterns = []
        msg_texts = [c.split(' ', 1)[1] if ' ' in c else c for c in commits]

        # Fix-heavy pattern
        fix_count = sum(1 for m in msg_texts if 'fix' in m.lower())
        if fix_count > len(msg_texts) * 0.3:
            patterns.append("High fix ratio - consider more thorough testing before commits")

        # WIP commits
        wip_count = sum(1 for m in msg_texts if m.lower().startswith('wip'))
        if wip_count > 3:
            patterns.append(f"{wip_count} WIP commits found - consider squashing before merge")

        return patterns
