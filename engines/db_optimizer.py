"""
Meta-Test v2.0 APEX - Engine: Database Query Optimizer
NOBODY ELSE HAS THIS.

Detects slow queries, missing indexes, N+1 patterns,
and generates EXPLAIN suggestions for SQL optimization.
"""

import re
from typing import Dict, List

class DatabaseOptimizerEngine:
    """
    Optimize database queries and detect common performance anti-patterns.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    ANTI_PATTERNS = {
        "select_star": {
            "pattern": r'SELECT\s+\*\s+FROM',
            "severity": "medium",
            "description": "SELECT * fetches all columns - wastes bandwidth and memory",
            "fix": "Select only needed columns: SELECT id, name FROM users"
        },
        "missing_where_clause": {
            "pattern": r'SELECT\s+.+\s+FROM\s+\w+(?!\s+WHERE)(?:\s*;|\s*$)',
            "severity": "high",
            "description": "Query without WHERE clause - scans entire table",
            "fix": "Add WHERE clause to limit results"
        },
        "n_plus_one_orm": {
            "pattern": r'for\s+\w+\s+in\s+\w+.*?:\s*\n\s+\w+\.\w+_set\.all\(\)|for\s+\w+\s+in\s+\w+.*?:\s*\n\s+\w+\.objects\.filter\(',
            "severity": "critical",
            "description": "N+1 query pattern - executes query per iteration",
            "fix": "Use select_related() or prefetch_related() to batch queries"
        },
        "like_leading_wildcard": {
            "pattern": r"LIKE\s+['\"]%",
            "severity": "high",
            "description": "LIKE with leading wildcard (%...) cannot use indexes",
            "fix": "Use full-text search (FTS) instead, or reverse-index pattern"
        },
        "or_in_where": {
            "pattern": r'WHERE\s+.+\s+OR\s+.+\s+OR\s+.+',
            "severity": "medium",
            "description": "Multiple OR conditions may prevent index usage",
            "fix": "Consider UNION ALL or IN clause, verify with EXPLAIN"
        },
        "subquery_in_where": {
            "pattern": r'WHERE\s+\w+\s+IN\s*\(SELECT',
            "severity": "medium",
            "description": "Subquery in WHERE may execute for each row",
            "fix": "Consider JOIN or EXISTS instead of IN (SELECT ...)"
        },
        "missing_limit": {
            "pattern": r'SELECT\s+.+\s+FROM\s+\w+(?!.*LIMIT)(?:\s*;|\s*$)',
            "severity": "medium",
            "description": "Query without LIMIT - may return unbounded results",
            "fix": "Add LIMIT clause to prevent accidentally fetching millions of rows"
        },
        "string_comparison_index": {
            "pattern": r'WHERE\s+\w+\s*=\s*["\']',
            "severity": "low",
            "description": "String comparison in WHERE - ensure index exists on column",
            "fix": "Verify column has index: CREATE INDEX idx_name ON table(column)"
        },
        "implicit_cast": {
            "pattern": r'WHERE\s+\w+\s*=\s*\d+',
            "severity": "low",
            "description": "Numeric comparison on potentially string column",
            "fix": "Ensure types match to prevent implicit cast that bypasses index"
        },
        "count_star": {
            "pattern": r'COUNT\(\*\)',
            "severity": "low",
            "description": "COUNT(*) may be slow on large tables without index",
            "fix": "For exact count, add appropriate index. For approx, use EXPLAIN estimate"
        }
    }

    def analyze_sql(self, code: str) -> Dict:
        """Analyze SQL queries for optimization opportunities."""
        findings = []

        for name, rule in self.ANTI_PATTERNS.items():
            matches = list(re.finditer(rule["pattern"], code, re.IGNORECASE | re.MULTILINE))
            for match in matches:
                line = code[:match.start()].count('\n') + 1
                findings.append({
                    "pattern": name,
                    "severity": rule["severity"],
                    "description": rule["description"],
                    "fix": rule["fix"],
                    "line": line,
                    "query_snippet": match.group()[:80]
                })

        # Check ORM patterns
        findings.extend(self._check_orm_patterns(code))

        critical = sum(1 for f in findings if f["severity"] == "critical")
        high = sum(1 for f in findings if f["severity"] == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "query_score": max(0, 100 - critical * 20 - high * 10),
            "findings": findings,
            "explain_suggestions": self._generate_explain_suggestions(findings)
        }

    def _check_orm_patterns(self, code: str) -> List[Dict]:
        """Check ORM-specific anti-patterns."""
        findings = []

        # Django: missing select_related/prefetch_related
        if re.search(r'\.objects\.all\(\)', code) and re.search(r'ForeignKey|OneToOneField', code):
            if not re.search(r'select_related|prefetch_related', code):
                findings.append({
                    "pattern": "missing_eager_loading",
                    "severity": "high",
                    "description": "Querying model with ForeignKeys without eager loading",
                    "fix": "Use .select_related() for ForeignKey/OneToOne, .prefetch_related() for ManyToMany",
                    "line": 0,
                    "query_snippet": ""
                })

        # SQLAlchemy: lazy loading in loops
        if re.search(r'for\s+\w+\s+in\s+.*?\.query\.', code, re.DOTALL):
            if not re.search(r'joinedload|subqueryload|contains_eager', code):
                findings.append({
                    "pattern": "lazy_loading_in_loop",
                    "severity": "high",
                    "description": "Lazy loading in iteration - N+1 query pattern",
                    "fix": "Use .options(joinedload(Model.relationship))",
                    "line": 0,
                    "query_snippet": ""
                })

        # Missing bulk operations
        if re.search(r'for\s+\w+\s+in\s+.*?:\s*\n\s+\w+\.save\(\)', code, re.DOTALL):
            findings.append({
                "pattern": "bulk_save",
                "severity": "medium",
                "description": "Saving objects in loop - use bulk_create/bulk_update",
                "fix": "Use bulk_create() or bulk_update() for batch operations",
                "line": 0,
                "query_snippet": ""
            })

        return findings

    def _generate_explain_suggestions(self, findings: List[Dict]) -> List[str]:
        """Generate EXPLAIN suggestions for flagged queries."""
        suggestions = []
        for f in findings:
            if f["pattern"] in ("select_star", "missing_where_clause", "like_leading_wildcard"):
                suggestions.append(f"EXPLAIN ANALYZE {f.get('query_snippet', 'your_query')}")
        return suggestions[:5]
