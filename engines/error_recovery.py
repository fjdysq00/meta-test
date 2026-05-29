"""
Meta-Test v2.0 APEX - Engine: Error Recovery Advisor
NOBODY ELSE HAS THIS.

Given an error message or stack trace, provides specific fix suggestions
with code examples. Not just "here's what's wrong" but "here's exactly how to fix it."
"""

import re
from typing import Dict, List

ERROR_PATTERNS = {
    "python": {
        "TypeError: unhashable type": {
            "cause": "Using a list or dict as a dictionary key or set member",
            "fix": "Convert to tuple (for lists) or frozenset (for sets): d[tuple(my_list)] = value",
            "example": "d = {tuple([1,2,3]): 'ok'}  # Instead of d[[1,2,3]]"
        },
        "AttributeError: NoneType": {
            "cause": "Variable is None when you try to access an attribute",
            "fix": "Add None check: if obj is not None: obj.method()",
            "example": "result = obj.method() if obj else default_value"
        },
        "IndentationError": {
            "cause": "Inconsistent indentation (mixing tabs and spaces)",
            "fix": "Use consistent indentation. Configure editor to use spaces (4 spaces per indent).",
            "example": "Use: python -m tabnanny your_file.py"
        },
        "KeyError": {
            "cause": "Accessing a dictionary key that doesn't exist",
            "fix": "Use dict.get(key, default) or check 'if key in dict'",
            "example": "value = my_dict.get('key', 'default_value')"
        },
        "IndexError: list index out of range": {
            "cause": "Accessing an index beyond the list length",
            "fix": "Check len() first, or use try/except, or check if list is non-empty",
            "example": "if my_list: first = my_list[0]"
        },
        "ModuleNotFoundError": {
            "cause": "Python can't find the module - wrong name or not installed",
            "fix": "pip install module_name, or check spelling and sys.path",
            "example": "pip install package_name  # or check: import sys; print(sys.path)"
        },
        "RecursionError": {
            "cause": "Function calls itself infinitely (no base case or base case never reached)",
            "fix": "Add a base case / termination condition, or increase sys.setrecursionlimit()",
            "example": "def f(n): return n if n <= 1 else f(n-1) + f(n-2)"
        },
        "ValueError: too many values to unpack": {
            "cause": "Number of variables doesn't match number of values",
            "fix": "Use *rest to capture remaining values: a, b, *rest = iterable",
            "example": "first, *middle, last = [1, 2, 3, 4, 5]"
        },
        "FileNotFoundError": {
            "cause": "File doesn't exist at the specified path",
            "fix": "Check path with os.path.exists() before opening, or use pathlib.Path.exists()",
            "example": "from pathlib import Path; if Path('file.txt').exists(): ..."
        },
        "PermissionError": {
            "cause": "No permission to access the file/directory",
            "fix": "Check file permissions. On Linux/Mac: ls -la. Run with appropriate user.",
            "example": "os.chmod('file.txt', 0o644)  # Or check: os.access('file.txt', os.R_OK)"
        },
    },
    "javascript": {
        "TypeError: Cannot read property of undefined": {
            "cause": "Object is undefined when trying to access a property",
            "fix": "Use optional chaining: obj?.property, or check: if (obj) { obj.prop }",
            "example": "const value = obj?.nested?.property ?? 'default'"
        },
        "ReferenceError: is not defined": {
            "cause": "Variable used before declaration or outside scope",
            "fix": "Declare variable before use, or check scope/import",
            "example": "let x; // Declare first; x = value; // Then assign"
        },
        "SyntaxError: Unexpected token": {
            "cause": "Syntax error - missing bracket, comma, or invalid syntax",
            "fix": "Check for missing brackets, commas, or semicolons near the error line",
            "example": "Run: node --check your_file.js"
        },
        "RangeError: Maximum call stack exceeded": {
            "cause": "Infinite recursion or circular reference",
            "fix": "Add base case to recursive function, or check for circular references",
            "example": "Add: if (depth > MAX_DEPTH) return;"
        },
        "CORS error": {
            "cause": "Cross-origin request blocked by browser",
            "fix": "Configure CORS headers on server, or use a proxy",
            "example": "Server: res.setHeader('Access-Control-Allow-Origin', '*')"
        },
    },
    "typescript": {
        "Type 'X' is not assignable to type 'Y'": {
            "cause": "Type mismatch - assigning wrong type",
            "fix": "Use correct type, or cast with 'as Type' if you're sure it's safe",
            "example": "const x: TypeY = value as TypeY; // Or fix the source type"
        },
        "Property 'X' does not exist on type 'Y'": {
            "cause": "Accessing a property that doesn't exist on the type",
            "fix": "Add property to interface, use type guard, or use (obj as any).prop",
            "example": "interface Y { X: string; } // Add the property"
        },
    }
}


class ErrorRecoveryEngine:
    """
    Provide specific fix suggestions for common errors.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def diagnose(self, error_message: str, language: str = "auto") -> Dict:
        """Diagnose an error and provide fix suggestions."""
        findings = []

        if language == "auto":
            language = self._detect_language(error_message)

        patterns = ERROR_PATTERNS.get(language, {})

        for error_key, info in patterns.items():
            if error_key.lower() in error_message.lower():
                findings.append({
                    "error": error_key,
                    "cause": info["cause"],
                    "fix": info["fix"],
                    "example": info["example"],
                    "confidence": "high"
                })

        # Generic patterns
        if not findings:
            findings.extend(self._generic_diagnosis(error_message))

        return {
            "language": language,
            "matches": len(findings),
            "diagnoses": findings,
            "confidence": findings[0]["confidence"] if findings else "low"
        }

    def _detect_language(self, error: str) -> str:
        """Detect programming language from error message."""
        if any(kw in error for kw in ['Traceback', 'File "', 'SyntaxError:', 'Python']):
            return "python"
        if any(kw in error for kw in ['node:', 'TypeError:', 'at Object.', 'node_modules']):
            return "javascript"
        if any(kw in error for kw in ['TS', '.ts(', 'typescript']):
            return "typescript"
        if any(kw in error for kw in ['panic:', 'goroutine', 'Go ']):
            return "go"
        return "python"

    def _generic_diagnosis(self, error: str) -> List[Dict]:
        """Generic error diagnosis for unrecognized errors."""
        findings = []

        if "timeout" in error.lower():
            findings.append({
                "error": "Timeout",
                "cause": "Operation took too long to complete",
                "fix": "Increase timeout value, optimize the operation, or add retry logic",
                "example": "result = func(timeout=30)  # Increase timeout",
                "confidence": "medium"
            })

        if "memory" in error.lower() or "oom" in error.lower():
            findings.append({
                "error": "Out of Memory",
                "cause": "Process exceeded available memory",
                "fix": "Process data in chunks, use generators, or increase memory limit",
                "example": "for chunk in pd.read_csv('big.csv', chunksize=10000): process(chunk)",
                "confidence": "medium"
            })

        if "connection" in error.lower() and ("refused" in error.lower() or "reset" in error.lower()):
            findings.append({
                "error": "Connection Error",
                "cause": "Cannot connect to server/service",
                "fix": "Check if service is running, verify host/port, check firewall",
                "example": "curl -v http://localhost:8080/health  # Test connectivity",
                "confidence": "medium"
            })

        if not findings:
            findings.append({
                "error": "Unknown",
                "cause": "Could not determine specific cause",
                "fix": "Search the error message on Stack Overflow or check the documentation",
                "example": "Try: 'python error message here' site:stackoverflow.com",
                "confidence": "low"
            })

        return findings
