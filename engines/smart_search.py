"""
Meta-Test v2.0 APEX - Engine: Codebase Search Intelligence
NOBODY ELSE HAS THIS.

Smart code search that understands INTENT, not just keywords.
Finds: "Where is auth handled?" not just "grep auth".
"""

import re
import os
from pathlib import Path
from typing import Dict, List
from collections import defaultdict

# Semantic mappings: concept -> code patterns
SEMANTIC_MAP = {
    "authentication": {
        "patterns": [r'auth', r'login', r'session', r'jwt', r'token', r'oauth', r'passport', r'cookie'],
        "file_patterns": ['*auth*', '*login*', '*session*', '*passport*'],
        "weight": 1.0
    },
    "authorization": {
        "patterns": [r'permission', r'role', r'rbac', r'acl', r'access.control', r'guard', r'middleware.*auth'],
        "file_patterns": ['*permission*', '*role*', '*guard*'],
        "weight": 1.0
    },
    "database": {
        "patterns": [r'model', r'migration', r'schema', r'repository', r'orm', r'query', r'table'],
        "file_patterns": ['*model*', '*migration*', '*schema*', '*entity*'],
        "weight": 1.0
    },
    "api_endpoints": {
        "patterns": [r'route', r'endpoint', r'controller', r'handler', r'@app\.|@router\.|express\(\)'],
        "file_patterns": ['*route*', '*controller*', '*handler*', '*api*'],
        "weight": 1.0
    },
    "error_handling": {
        "patterns": [r'catch', r'except', r'error', r'exception', r'throw', r'raise', r'onError'],
        "file_patterns": ['*error*', '*exception*'],
        "weight": 0.8
    },
    "caching": {
        "patterns": [r'cache', r'redis', r'memcache', r'ttl', r'expire'],
        "file_patterns": ['*cache*', '*redis*'],
        "weight": 1.0
    },
    "file_upload": {
        "patterns": [r'upload', r'multipart', r'file.*input', r's3.*put', r'blob', r'storage'],
        "file_patterns": ['*upload*', '*storage*', '*file*'],
        "weight": 1.0
    },
    "email": {
        "patterns": [r'email', r'smtp', r'sendgrid', r'mail', r'notification'],
        "file_patterns": ['*email*', '*mail*', '*notification*'],
        "weight": 1.0
    },
    "payment": {
        "patterns": [r'payment', r'stripe', r'billing', r'subscription', r'invoice', r'charge'],
        "file_patterns": ['*payment*', '*billing*', '*stripe*'],
        "weight": 1.0
    },
    "testing": {
        "patterns": [r'test', r'spec', r'describe.*it.*expect', r'assert', r'mock', r'fixture'],
        "file_patterns": ['*test*', '*spec*', '*__tests__*'],
        "weight": 0.8
    },
    "logging": {
        "patterns": [r'log', r'logger', r'winston', r'pino', r'logging', r'console\.log'],
        "file_patterns": ['*log*', '*logger*'],
        "weight": 0.7
    },
    "configuration": {
        "patterns": [r'config', r'settings', r'env', r'environment', r'dotenv'],
        "file_patterns": ['*config*', '*.env*', '*settings*'],
        "weight": 0.8
    },
    "middleware": {
        "patterns": [r'middleware', r'interceptor', r'filter', r'hook', r'plugin'],
        "file_patterns": ['*middleware*', '*interceptor*'],
        "weight": 1.0
    },
    "websocket": {
        "patterns": [r'websocket', r'socket\.io', r'ws://', r'wss://', r'realtime', r'event.?source'],
        "file_patterns": ['*socket*', '*ws*', '*realtime*'],
        "weight": 1.0
    },
    "validation": {
        "patterns": [r'validate', r'validator', r'schema', r'joi', r'zod', r'yup', r'sanitiz'],
        "file_patterns": ['*valid*', '*schema*'],
        "weight": 1.0
    },
}


class SearchEngine:
    """
    Smart codebase search that understands intent.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def semantic_search(self, query: str, project_root: str) -> Dict:
        """Search for concepts, not just keywords."""
        query_lower = query.lower()

        # Find matching semantic concepts
        matched_concepts = []
        for concept, config in SEMANTIC_MAP.items():
            if concept.replace('_', ' ') in query_lower or query_lower in concept.replace('_', ' '):
                matched_concepts.append((concept, config))
            # Also check if query keywords match patterns
            for pattern in config["patterns"]:
                if pattern.replace('\\b', '').replace(r'\.', '') in query_lower:
                    matched_concepts.append((concept, config))
                    break

        if not matched_concepts:
            # Fall back to keyword search
            return self._keyword_search(query, project_root)

        # Search for matching files
        root = Path(project_root)
        results = []

        for concept, config in matched_concepts:
            # Search by file patterns
            for file_pattern in config["file_patterns"]:
                for filepath in root.rglob(file_pattern):
                    if filepath.is_file() and '.git' not in str(filepath):
                        results.append({
                            "file": str(filepath.relative_to(root)),
                            "concept": concept,
                            "match_type": "file_name",
                            "confidence": 0.8
                        })

            # Search by code patterns
            for ext in ['*.py', '*.js', '*.ts', '*.jsx', '*.tsx', '*.go']:
                for filepath in root.rglob(ext):
                    if '.git' in str(filepath) or 'node_modules' in str(filepath):
                        continue
                    try:
                        content = filepath.read_text(encoding='utf-8', errors='ignore')
                        for pattern in config["patterns"]:
                            if re.search(pattern, content, re.IGNORECASE):
                                # Count occurrences for relevance
                                count = len(re.findall(pattern, content, re.IGNORECASE))
                                results.append({
                                    "file": str(filepath.relative_to(root)),
                                    "concept": concept,
                                    "match_type": "code_content",
                                    "occurrences": count,
                                    "confidence": min(1.0, count * 0.1 + 0.5)
                                })
                                break
                    except Exception:
                        continue

        # Deduplicate and rank
        seen = set()
        unique_results = []
        for r in sorted(results, key=lambda x: x.get("confidence", 0), reverse=True):
            key = (r["file"], r["concept"])
            if key not in seen:
                seen.add(key)
                unique_results.append(r)

        return {
            "query": query,
            "concepts_matched": [c[0] for c in matched_concepts],
            "results_count": len(unique_results),
            "results": unique_results[:20],
            "summary": self._generate_summary(unique_results, matched_concepts)
        }

    def _keyword_search(self, query: str, project_root: str) -> Dict:
        """Fallback keyword search."""
        root = Path(project_root)
        results = []
        keywords = query.lower().split()

        for ext in ['*.py', '*.js', '*.ts', '*.jsx', '*.tsx']:
            for filepath in root.rglob(ext):
                if '.git' in str(filepath) or 'node_modules' in str(filepath):
                    continue
                try:
                    content = filepath.read_text(encoding='utf-8', errors='ignore')
                    content_lower = content.lower()

                    matches = sum(1 for kw in keywords if kw in content_lower)
                    if matches > 0:
                        # Find specific matching lines
                        matching_lines = []
                        for i, line in enumerate(content.split('\n'), 1):
                            if any(kw in line.lower() for kw in keywords):
                                matching_lines.append({"line": i, "text": line.strip()[:100]})

                        results.append({
                            "file": str(filepath.relative_to(root)),
                            "keyword_matches": matches,
                            "matching_lines": matching_lines[:5],
                            "confidence": matches / len(keywords) if keywords else 0
                        })
                except Exception:
                    continue

        results.sort(key=lambda x: x.get("confidence", 0), reverse=True)

        return {
            "query": query,
            "concepts_matched": ["keyword_search"],
            "results_count": len(results),
            "results": results[:20],
            "summary": f"Found {len(results)} files matching keywords: {', '.join(keywords)}"
        }

    def _generate_summary(self, results: List[Dict], concepts: List) -> str:
        """Generate a human-readable summary."""
        if not results:
            return "No matching files found."

        concept_names = [c[0] for c in concepts]
        files_by_concept = defaultdict(list)
        for r in results:
            files_by_concept[r["concept"]].append(r["file"])

        summary_parts = []
        for concept, files in files_by_concept.items():
            summary_parts.append(f"{concept}: {len(files)} files ({', '.join(files[:3])})")

        return " | ".join(summary_parts)

    def find_entry_points(self, project_root: str) -> Dict:
        """Find the main entry points of the project."""
        root = Path(project_root)
        entry_points = []

        # Common entry point files
        entry_files = [
            'main.py', 'app.py', 'server.py', 'manage.py', 'cli.py',
            'index.js', 'index.ts', 'main.js', 'main.ts', 'server.js',
            'app.js', 'app.ts', 'main.go', 'cmd/main.go',
        ]

        for ef in entry_files:
            for match in root.rglob(ef):
                if '.git' not in str(match) and 'node_modules' not in str(match):
                    entry_points.append({
                        "file": str(match.relative_to(root)),
                        "type": "known_entry_point"
                    })

        # Check package.json for entry points
        pkg = root / 'package.json'
        if pkg.exists():
            try:
                import json
                data = json.loads(pkg.read_text(encoding='utf-8', errors='ignore'))
                for field in ['main', 'module', 'bin', 'exports']:
                    if field in data:
                        entry_points.append({
                            "file": str(data[field]) if isinstance(data[field], str) else "multiple",
                            "type": f"package.json:{field}"
                        })
            except Exception:
                pass

        return {
            "entry_points": entry_points,
            "count": len(entry_points)
        }
