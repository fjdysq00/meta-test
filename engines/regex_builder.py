"""
Meta-Test v2.0 APEX - Engine: Regex Builder & Tester
NOBODY ELSE HAS THIS.

Helps build, test, and debug regular expressions with
explanation, optimization suggestions, and test cases.
"""

import re
import time
from typing import Dict, List, Tuple

# Common regex patterns with explanations
COMMON_PATTERNS = {
    "email": {
        "pattern": r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}',
        "description": "Standard email address",
        "matches": ["user@example.com", "test.email+tag@domain.co.uk"],
        "not_matches": ["@nodomain", "no_at_sign", "user@"]
    },
    "url": {
        "pattern": r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+',
        "description": "HTTP/HTTPS URL",
        "matches": ["https://example.com", "http://sub.domain.org/path"],
        "not_matches": ["ftp://files.com", "not_a_url"]
    },
    "ipv4": {
        "pattern": r'\b(?:\d{1,3}\.){3}\d{1,3}\b',
        "description": "IPv4 address",
        "matches": ["192.168.1.1", "10.0.0.1"],
        "not_matches": ["999.999.999.999", "not.an.ip.address"]
    },
    "iso_date": {
        "pattern": r'\d{4}-(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])',
        "description": "ISO 8601 date (YYYY-MM-DD)",
        "matches": ["2026-01-15", "2025-12-31"],
        "not_matches": ["2026-13-01", "not-a-date"]
    },
    "hex_color": {
        "pattern": r'#(?:[0-9a-fA-F]{3}){1,2}\b',
        "description": "CSS hex color code",
        "matches": ["#FF6B6B", "#fff", "#000000"],
        "not_matches": ["#GGG", "red"]
    },
    "credit_card": {
        "pattern": r'\b(?:\d[ -]*?){13,16}\b',
        "description": "Credit card number (13-16 digits)",
        "matches": ["4111 1111 1111 1111", "4111-1111-1111-1111"],
        "not_matches": ["123", "not_a_card"]
    },
    "phone_us": {
        "pattern": r'(?:\+1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
        "description": "US phone number",
        "matches": ["+1-555-123-4567", "(555) 123-4567"],
        "not_matches": ["123", "not-a-phone"]
    },
    "semver": {
        "pattern": r'\bv?(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)(?:-(?:0|[1-9]\d*|\w[\w-]*)(?:\.(?:0|[1-9]\d*|\w[\w-]*))*)?(?:\+[\w][\w.-]*)?\b',
        "description": "Semantic version",
        "matches": ["1.0.0", "v2.3.1-beta.1"],
        "not_matches": ["1.0", "not_semver"]
    }
}


class RegexEngine:
    """
    Build, test, debug, and optimize regular expressions.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def test_pattern(self, pattern: str, test_strings: List[str]) -> Dict:
        """Test a regex pattern against multiple strings."""
        results = []
        start = time.time()

        try:
            compiled = re.compile(pattern)
        except re.error as e:
            return {
                "valid": False,
                "error": str(e),
                "suggestion": self._suggest_fix(str(e))
            }

        for test in test_strings:
            match = compiled.search(test)
            results.append({
                "input": test,
                "matches": bool(match),
                "match": match.group() if match else None,
                "span": match.span() if match else None
            })

        elapsed = time.time() - start

        # Check for performance issues
        perf = self._check_performance(pattern)

        return {
            "valid": True,
            "pattern": pattern,
            "explanation": self._explain_pattern(pattern),
            "results": results,
            "execution_time_ms": round(elapsed * 1000, 2),
            "performance": perf,
            "optimization": self._suggest_optimization(pattern)
        }

    def explain(self, pattern: str) -> Dict:
        """Explain a regex pattern in plain English."""
        return {
            "pattern": pattern,
            "explanation": self._explain_pattern(pattern),
            "breakdown": self._breakdown_pattern(pattern),
            "complexity": self._estimate_complexity(pattern)
        }

    def find_common(self, description: str) -> List[Dict]:
        """Find common regex patterns matching a description."""
        desc_lower = description.lower()
        matches = []

        for name, info in COMMON_PATTERNS.items():
            if name.replace('_', ' ') in desc_lower or desc_lower in info["description"].lower():
                matches.append({
                    "name": name,
                    "pattern": info["pattern"],
                    "description": info["description"],
                    "example_matches": info["matches"],
                    "example_non_matches": info["not_matches"]
                })

        return matches

    def _explain_pattern(self, pattern: str) -> str:
        """Generate plain English explanation of a regex."""
        parts = []

        token_map = {
            r'\d': "any digit (0-9)",
            r'\w': "any word character (letter, digit, underscore)",
            r'\s': "any whitespace",
            r'\b': "word boundary",
            r'.': "any character except newline",
            r'^': "start of string",
            r'$': "end of string",
            r'+': "one or more",
            r'*': "zero or more",
            r'?': "zero or one (optional)",
        }

        for token, desc in token_map.items():
            if token in pattern:
                parts.append(f"'{token}' = {desc}")

        if r'[' in pattern:
            char_classes = re.findall(r'\[([^\]]+)\]', pattern)
            for cc in char_classes:
                parts.append(f"[{cc}] = character class")

        if '(' in pattern:
            groups = len(re.findall(r'\((?!\?)', pattern))
            if groups:
                parts.append(f"{groups} capturing group(s)")

        return " | ".join(parts) if parts else "Pattern analysis"

    def _breakdown_pattern(self, pattern: str) -> List[Dict]:
        """Break down pattern into individual components."""
        breakdown = []
        i = 0
        while i < len(pattern):
            char = pattern[i]

            if char == '\\' and i + 1 < len(pattern):
                next_char = pattern[i + 1]
                named = {'d': 'digit', 'w': 'word-char', 's': 'whitespace', 'b': 'word-boundary', 'D': 'non-digit', 'W': 'non-word', 'S': 'non-whitespace'}
                breakdown.append({"token": f"\\{next_char}", "meaning": named.get(next_char, f"escaped {next_char}")})
                i += 2
            elif char in ('+', '*', '?'):
                quant = {'+': 'one or more', '*': 'zero or more', '?': 'optional'}
                breakdown.append({"token": char, "meaning": quant[char]})
                i += 1
            elif char == '{':
                end = pattern.index('}', i)
                quantifier = pattern[i:end+1]
                breakdown.append({"token": quantifier, "meaning": f"repeat {quantifier}"})
                i = end + 1
            elif char == '[':
                end = pattern.index(']', i)
                char_class = pattern[i:end+1]
                breakdown.append({"token": char_class, "meaning": "character class"})
                i = end + 1
            elif char == '(':
                breakdown.append({"token": "(", "meaning": "group start"})
                i += 1
            elif char == ')':
                breakdown.append({"token": ")", "meaning": "group end"})
                i += 1
            else:
                breakdown.append({"token": char, "meaning": f"literal '{char}'"})
                i += 1

        return breakdown

    def _check_performance(self, pattern: str) -> Dict:
        """Check for regex performance issues."""
        issues = []

        # Catastrophic backtracking patterns
        if re.search(r'(\.\*){2,}', pattern):
            issues.append("Multiple greedy wildcards - potential catastrophic backtracking")

        if re.search(r'([^)]+\+){3,}', pattern):
            issues.append("Multiple consecutive quantifiers - may cause exponential backtracking")

        if re.search(r'\(\.\*\)', pattern):
            issues.append("Greedy .* in group - consider using .*? (lazy) or [^\\s]+")

        return {
            "safe": len(issues) == 0,
            "issues": issues,
            "risk": "LOW" if len(issues) == 0 else "HIGH"
        }

    def _suggest_optimization(self, pattern: str) -> List[str]:
        """Suggest optimizations for a regex."""
        suggestions = []

        if '.*' in pattern:
            suggestions.append("Consider replacing .* with .*? (lazy) or a more specific character class")
        if pattern.count('(') > 5:
            suggestions.append("Many groups detected - consider using non-capturing groups (?:...)")
        if re.search(r'\[a-zA-Z0-9_\]', pattern):
            suggestions.append("[a-zA-Z0-9_] can be simplified to \\w")

        return suggestions

    def _suggest_fix(self, error: str) -> str:
        """Suggest fix for regex errors."""
        if "unbalanced parenthesis" in error:
            return "Check for missing closing parenthesis ')'"
        elif "unterminated character set" in error:
            return "Check for missing closing bracket ']'"
        elif "nothing to repeat" in error:
            return "Quantifier (+, *, ?) must follow a character or group"
        return "Check regex syntax documentation"

    def _estimate_complexity(self, pattern: str) -> str:
        """Estimate pattern complexity."""
        score = 0
        score += pattern.count('\\') * 1  # Escapes
        score += pattern.count('(') * 2   # Groups
        score += pattern.count('[') * 2   # Character classes
        score += pattern.count('{') * 1   # Quantifiers
        score += len(pattern) * 0.1       # Length

        if score < 5: return "SIMPLE"
        elif score < 15: return "MODERATE"
        elif score < 30: return "COMPLEX"
        else: return "VERY COMPLEX"
