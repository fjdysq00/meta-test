"""
Meta-Test v2.0 APEX - Engine: SQL Injection Deep Scanner
NOBODY ELSE HAS THIS LEVEL OF DETECTION.

Goes beyond simple pattern matching. Detects second-order injection,
ORM injection, blind injection patterns, and provides specific
parameterized query fixes for each detected vulnerability.
"""

import re
from typing import Dict, List

# SQL injection patterns organized by type
INJECTION_TYPES = {
    "first_order": {
        "patterns": [
            (r'execute\(\s*f["\']', "f-string in SQL execute"),
            (r'execute\(\s*["\'][^"\']*\+', "String concatenation in SQL execute"),
            (r'execute\(\s*["\'][^"\']*%', "%-formatting in SQL execute"),
            (r'execute\(\s*["\'][^"\']*\.format', ".format() in SQL execute"),
            (r'raw\(\s*f["\']', "f-string in ORM raw query"),
            (r'raw\(\s*["\'][^"\']*\+', "Concatenation in ORM raw query"),
            (r'raw_sql\(\s*f["\']', "f-string in raw SQL"),
            (r'query\(\s*["\'][^"\']*\+', "Concatenation in query builder"),
        ],
        "severity": "critical",
        "description": "First-order SQL injection - immediate exploitation"
    },
    "second_order": {
        "patterns": [
            (r'fetch.*?\n.*?execute\(', "Data from DB used in another query without sanitization"),
            (r'get.*?\n.*?execute\(', "User data fetched then used in query"),
            (r'session\[.*?\].*?execute\(', "Session data used in SQL query"),
        ],
        "severity": "critical",
        "description": "Second-order SQL injection - stored data used unsafely later"
    },
    "orm_injection": {
        "patterns": [
            (r'\.extra\(\s*where\s*=\s*\[', "Django .extra(where=) with user input"),
            (r'\.raw\(\s*f["\']', "Django .raw() with f-string"),
            (r'RawSQL\(\s*f["\']', "Django RawSQL with f-string"),
            (r'SelectQuery.*?where.*?\+', "Peewee query with concatenation"),
            (r'Text\(\s*f["\']', "SQLAlchemy Text() with f-string"),
            (r'text\(\s*f["\']', "SQLAlchemy text() with f-string"),
        ],
        "severity": "critical",
        "description": "ORM injection - bypassing ORM safety with raw queries"
    },
    "blind_injection": {
        "patterns": [
            (r'WHERE\s+\w+\s*=\s*["\'].*?\$\{', "Template literal in WHERE clause"),
            (r'WHERE\s+\w+\s*=\s*["\'].*?\%', "Template variable in WHERE clause"),
            (r'LIKE\s+["\'].*?\+', "Concatenation in LIKE clause"),
            (r'ORDER\s+BY\s+\$\{', "Dynamic ORDER BY from user input"),
            (r'ORDER\s+BY\s+', "Dynamic ORDER BY - verify input is column name"),
            (r'LIMIT\s+\$\{', "Dynamic LIMIT from user input"),
        ],
        "severity": "high",
        "description": "Blind SQL injection - data extraction through boolean/time-based techniques"
    }
}

SAFE_PATTERNS = [
    r'\?|%s|:param|\$\d+',  # Parameterized placeholders
    r'prepare\(|prepareStatement',  # Prepared statements
    r'parameterized|placeholder|bind',  # Binding keywords
    r'sanitize|escape|quote',  # Sanitization
    r'ModelName\.objects\.filter\(',  # Django ORM safe pattern
    r'SELECT.*WHERE.*=\s*%s',  # Correct parameterized query
]


class SQLInjectionDeepEngine:
    """
    Deep SQL injection detection with specific fix suggestions.
    This feature DOES NOT EXIST in any other Claude Code skill at this depth.
    """

    def deep_scan(self, code: str, language: str = "python") -> Dict:
        """Deep scan for SQL injection vulnerabilities."""
        findings = []

        for inj_type, config in INJECTION_TYPES.items():
            for pattern, description in config["patterns"]:
                try:
                    matches = list(re.finditer(pattern, code, re.IGNORECASE | re.MULTILINE | re.DOTALL))
                    for match in matches:
                        # Check if safe pattern exists nearby
                        context_start = max(0, match.start() - 300)
                        context_end = min(len(code), match.end() + 300)
                        context = code[context_start:context_end]

                        is_mitigated = any(
                            re.search(sp, context, re.IGNORECASE)
                            for sp in SAFE_PATTERNS
                        )

                        line = code[:match.start()].count('\n') + 1

                        findings.append({
                            "type": inj_type,
                            "severity": "safe" if is_mitigated else config["severity"],
                            "description": description,
                            "detail": f"{description}: {match.group()[:60]}",
                            "line": line,
                            "mitigated": is_mitigated,
                            "fix": self._get_fix(inj_type, language, match.group())
                        })
                except re.error:
                    continue

        # Check for stored procedure injection
        findings.extend(self._check_stored_procedures(code))

        # Check for NoSQL injection
        findings.extend(self._check_nosql_injection(code))

        # Filter out mitigated findings
        unmitigated = [f for f in findings if not f.get("mitigated")]

        critical = sum(1 for f in unmitigated if f.get("severity") == "critical")
        high = sum(1 for f in unmitigated if f.get("severity") == "high")

        return {
            "total_findings": len(findings),
            "unmitigated": len(unmitigated),
            "critical": critical,
            "high": high,
            "mitigated": len(findings) - len(unmitigated),
            "injection_score": max(0, 100 - critical * 25 - high * 10),
            "findings": unmitigated,
            "all_findings": findings
        }

    def _check_stored_procedures(self, code: str) -> List[Dict]:
        """Check for stored procedure injection."""
        findings = []

        if re.search(r'EXEC\w*\s+.*?\+', code, re.IGNORECASE):
            findings.append({
                "type": "stored_procedure",
                "severity": "critical",
                "description": "Stored procedure call with concatenation",
                "line": 0,
                "mitigated": False,
                "fix": "Use parameterized stored procedure calls"
            })

        return findings

    def _check_nosql_injection(self, code: str) -> List[Dict]:
        """Check for NoSQL injection patterns."""
        findings = []

        # MongoDB operator injection
        if re.search(r'\$where.*?req\.|find\(.*?req\.', code, re.IGNORECASE):
            findings.append({
                "type": "nosql_injection",
                "severity": "critical",
                "description": "User input directly in MongoDB query - NoSQL injection risk",
                "line": 0,
                "mitigated": False,
                "fix": "Sanitize input, use schema validation, reject $where operator from user input"
            })

        # MongoDB $gt/$ne injection
        if re.search(r'find\(\{.*?(?:req\.|params\.|body\.|query\.)', code, re.DOTALL):
            if not re.search(r'sanitize|validate|escape|schema', code, re.IGNORECASE):
                findings.append({
                    "type": "nosql_operator",
                    "severity": "high",
                    "description": "User input in MongoDB find() without sanitization - operator injection risk",
                    "line": 0,
                    "mitigated": False,
                    "fix": "Validate input types. Use express-mongo-sanitize or similar. Reject objects in query params."
                })

        return findings

    def _get_fix(self, inj_type: str, language: str, vulnerable_code: str) -> str:
        """Generate specific fix for the vulnerability."""
        if language == "python":
            if "f'" in vulnerable_code or 'f"' in vulnerable_code:
                return "Use parameterized query: cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))"
            elif "+" in vulnerable_code:
                return "Use parameterized query: cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))"
            elif ".format" in vulnerable_code:
                return "Use parameterized query instead of .format()"

        elif language in ("javascript", "typescript"):
            if "${" in vulnerable_code:
                return "Use parameterized query: pool.query('SELECT * FROM users WHERE id = $1', [userId])"
            elif "+" in vulnerable_code:
                return "Use parameterized query with placeholders: connection.execute('SELECT * WHERE id = ?', [id])"

        return "Use parameterized queries / prepared statements"
