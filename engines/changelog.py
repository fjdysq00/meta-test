"""
Meta-Test v2.0 APEX - Engine: Changelog Generator
NOBODY ELSE HAS THIS.

Generates structured changelogs from git commits using
conventional commit analysis and semantic versioning.
"""

import re
import subprocess
from typing import Dict, List
from datetime import datetime
from collections import defaultdict

class ChangelogEngine:
    """
    Generate structured changelogs from git history.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    COMMIT_TYPES = {
        "feat": {"label": "Features", "emoji": "✨", "semver": "minor"},
        "fix": {"label": "Bug Fixes", "emoji": "🐛", "semver": "patch"},
        "perf": {"label": "Performance", "emoji": "⚡", "semver": "patch"},
        "refactor": {"label": "Refactoring", "emoji": "♻️", "semver": "patch"},
        "docs": {"label": "Documentation", "emoji": "📚", "semver": "patch"},
        "test": {"label": "Tests", "emoji": "🧪", "semver": "none"},
        "ci": {"label": "CI/CD", "emoji": "🔧", "semver": "none"},
        "chore": {"label": "Chores", "emoji": "🔨", "semver": "none"},
        "style": {"label": "Style", "emoji": "💄", "semver": "none"},
        "build": {"label": "Build", "emoji": "📦", "semver": "patch"},
        "revert": {"label": "Reverts", "emoji": "⏪", "semver": "patch"},
        "fix!": {"label": "BREAKING CHANGES", "emoji": "💥", "semver": "major"},
        "feat!": {"label": "BREAKING CHANGES", "emoji": "💥", "semver": "major"},
    }

    def generate_from_git(self, project_root: str, since_tag: str = "") -> Dict:
        """Generate changelog from git history."""
        try:
            cmd = ['git', 'log', '--oneline', '--no-merges']
            if since_tag:
                cmd.append(f'{since_tag}..HEAD')
            else:
                cmd.extend(['-n', '50'])

            result = subprocess.run(
                cmd, capture_output=True, text=True, cwd=project_root, timeout=30
            )

            commits = []
            for line in result.stdout.strip().split('\n'):
                if not line.strip():
                    continue
                parts = line.split(' ', 1)
                hash_id = parts[0]
                message = parts[1] if len(parts) > 1 else ''
                commits.append(self._parse_commit(hash_id, message))

            return self._build_changelog(commits)

        except Exception as e:
            return {"error": str(e), "commits": [], "changelog": ""}

    def generate_from_text(self, commits_text: str) -> Dict:
        """Generate changelog from a text list of commits."""
        commits = []
        for line in commits_text.strip().split('\n'):
            line = line.strip()
            if not line:
                continue
            parts = line.split(' ', 1)
            hash_id = parts[0][:8] if len(parts[0]) >= 8 else parts[0]
            message = parts[1] if len(parts) > 1 else ''
            commits.append(self._parse_commit(hash_id, message))

        return self._build_changelog(commits)

    def _parse_commit(self, hash_id: str, message: str) -> Dict:
        """Parse a commit message using conventional commit format."""
        # Try conventional commit format
        match = re.match(
            r'^(feat|fix|perf|refactor|docs|test|ci|chore|style|build|revert)'
            r'(?:\(([^)]+)\))?'  # scope (optional)
            r'(!)?'              # breaking change marker
            r':\s*(.+)',         # description
            message
        )

        if match:
            commit_type = match.group(1)
            scope = match.group(2) or ""
            breaking = bool(match.group(3))
            description = match.group(4)

            if breaking:
                commit_type += "!"

            return {
                "hash": hash_id,
                "type": commit_type,
                "scope": scope,
                "description": description,
                "breaking": breaking,
                "conventional": True
            }

        # Non-conventional commit
        return {
            "hash": hash_id,
            "type": "other",
            "scope": "",
            "description": message,
            "breaking": False,
            "conventional": False
        }

    def _build_changelog(self, commits: List[Dict]) -> Dict:
        """Build structured changelog from parsed commits."""
        sections = defaultdict(list)
        breaking_changes = []
        total = len(commits)
        conventional = sum(1 for c in commits if c["conventional"])

        for commit in commits:
            if commit["breaking"]:
                breaking_changes.append(commit)

            ctype = commit["type"]
            if ctype in self.COMMIT_TYPES:
                sections[ctype].append(commit)
            else:
                sections["other"].append(commit)

        # Generate markdown
        md_lines = ["# Changelog\n"]

        if breaking_changes:
            md_lines.append("## BREAKING CHANGES\n")
            for c in breaking_changes:
                scope = f"**{c['scope']}**: " if c['scope'] else ""
                md_lines.append(f"- {scope}{c['description']} ({c['hash']})")
            md_lines.append("")

        for commit_type, info in self.COMMIT_TYPES.items():
            if commit_type in sections and sections[commit_type]:
                md_lines.append(f"## {info['emoji']} {info['label']}\n")
                for c in sections[commit_type]:
                    scope = f"**{c['scope']}**: " if c['scope'] else ""
                    md_lines.append(f"- {scope}{c['description']} ({c['hash']})")
                md_lines.append("")

        changelog = "\n".join(md_lines)

        # Suggest next version
        semver_suggestion = self._suggest_semver(commits)

        return {
            "total_commits": total,
            "conventional_commits": conventional,
            "conventional_rate": f"{conventional / max(total, 1) * 100:.0f}%",
            "sections": {k: len(v) for k, v in sections.items()},
            "breaking_changes": len(breaking_changes),
            "changelog": changelog,
            "semver_suggestion": semver_suggestion
        }

    def _suggest_semver(self, commits: List[Dict]) -> Dict:
        """Suggest next version based on conventional commits."""
        has_breaking = any(c["breaking"] for c in commits)
        has_feat = any(c["type"] == "feat" for c in commits)
        has_fix = any(c["type"] == "fix" for c in commits)

        if has_breaking:
            return {"bump": "major", "reason": "Contains breaking changes"}
        elif has_feat:
            return {"bump": "minor", "reason": "Contains new features"}
        elif has_fix or has_feat:
            return {"bump": "patch", "reason": "Contains bug fixes"}
        else:
            return {"bump": "patch", "reason": "Maintenance changes"}

    def audit_commit_quality(self, project_root: str) -> Dict:
        """Audit overall commit message quality."""
        try:
            result = subprocess.run(
                ['git', 'log', '--oneline', '-n', '200'],
                capture_output=True, text=True, cwd=project_root, timeout=30
            )

            commits = result.stdout.strip().split('\n')
            total = len(commits)
            conventional = 0
            types = defaultdict(int)
            bad_commits = []

            for commit in commits:
                msg = commit.split(' ', 1)[1] if ' ' in commit else commit
                match = re.match(r'^(feat|fix|perf|refactor|docs|test|ci|chore|style|build|revert)(?:\(.+?\))?:', msg)
                if match:
                    conventional += 1
                    types[match.group(1)] += 1
                elif len(msg.strip()) < 10:
                    bad_commits.append({"message": msg, "issue": "Too short"})
                elif re.match(r'^(wip|temp|asdf|test$|tmp|fix$)', msg.strip(), re.IGNORECASE):
                    bad_commits.append({"message": msg, "issue": "Placeholder/WIP"})

            return {
                "total_commits": total,
                "conventional_count": conventional,
                "conventional_rate": f"{conventional / max(total, 1) * 100:.1f}%",
                "type_distribution": dict(types),
                "bad_commits": bad_commits[:10],
                "quality_score": round(conventional / max(total, 1) * 100, 1)
            }
        except Exception as e:
            return {"error": str(e)}
