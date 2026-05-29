"""
Meta-Test v2.0 APEX - Engine: Concurrency Safety Checker
NOBODY ELSE HAS THIS.

Detects race conditions, deadlocks, thread-safety violations,
and async/await pitfalls. Critical for production code.
"""

import re
from typing import Dict, List

class ConcurrencySafetyEngine:
    """
    Detect concurrency bugs before they reach production.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze(self, code: str, language: str = "python") -> Dict:
        """Analyze code for concurrency safety issues."""
        findings = []

        # Python-specific checks
        if language == "python":
            findings.extend(self._check_python_thread_safety(code))
            findings.extend(self._check_async_issues(code))

        # JavaScript/TypeScript checks
        elif language in ("javascript", "typescript"):
            findings.extend(self._check_js_promise_issues(code))
            findings.extend(self._check_js_race_conditions(code))

        # General checks
        findings.extend(self._check_shared_mutable_state(code))
        findings.extend(self._check_lock_ordering(code))

        critical = sum(1 for f in findings if f["severity"] == "critical")
        high = sum(1 for f in findings if f["severity"] == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "concurrency_score": max(0, 100 - critical * 20 - high * 10),
            "findings": findings,
            "recommendations": self._recommendations(findings)
        }

    def _check_python_thread_safety(self, code: str) -> List[Dict]:
        findings = []

        # Global mutable state without locks
        globals_pattern = re.findall(r'^[a-z_]+\s*=\s*(?:\{|\[|set\()', code, re.MULTILINE)
        has_lock = 'Lock()' in code or 'RLock()' in code or 'threading.Lock' in code
        has_thread = 'Thread(' in code or 'threading.Thread' in code or 'concurrent' in code

        if globals_pattern and has_thread and not has_lock:
            findings.append({
                "type": "unsafe_global",
                "severity": "critical",
                "description": "Global mutable state accessed by threads without locks",
                "suggestion": "Use threading.Lock() or thread-local storage"
            })

        # Dict/list append in threads without lock
        if re.search(r'\.append\(|\.update\(|\.pop\(', code) and has_thread and not has_lock:
            findings.append({
                "type": "unsafe_mutation",
                "severity": "high",
                "description": "Mutable collection modified in multi-threaded context without synchronization",
                "suggestion": "Use queue.Queue for thread-safe collections, or protect with Lock"
            })

        # GIL assumptions
        if re.search(r'cpu_bound|multiprocessing', code) and 'Thread' in code:
            findings.append({
                "type": "gil_bypass",
                "severity": "medium",
                "description": "CPU-bound work in threads - GIL limits parallelism",
                "suggestion": "Use multiprocessing.Pool for CPU-bound work, not threading"
            })

        return findings

    def _check_async_issues(self, code: str) -> List[Dict]:
        findings = []

        # Sync calls in async context
        sync_calls = re.findall(r'async\s+def.*?(?=\n(?:async\s+)?def|\Z)', code, re.DOTALL)
        for func in sync_calls:
            if re.search(r'time\.sleep\((?!0)', func):
                findings.append({
                    "type": "blocking_in_async",
                    "severity": "critical",
                    "description": "time.sleep() in async function blocks the event loop",
                    "suggestion": "Use 'await asyncio.sleep()' instead"
                })
            if re.search(r'requests\.(?:get|post|put|delete)\(', func):
                findings.append({
                    "type": "blocking_http_in_async",
                    "severity": "critical",
                    "description": "requests library in async function blocks the event loop",
                    "suggestion": "Use 'aiohttp' or 'httpx' with async client"
                })
            if re.search(r'open\(|\.read\(\)|\.write\(', func):
                findings.append({
                    "type": "blocking_io_in_async",
                    "severity": "high",
                    "description": "Synchronous file I/O in async function",
                    "suggestion": "Use 'aiofiles' for async file operations"
                })

        # Missing await
        async_funcs = re.findall(r'async\s+def\s+(\w+)', code)
        for func_name in async_funcs:
            # Check if it's called without await
            if re.search(rf'(?<!await\s){func_name}\(', code):
                findings.append({
                    "type": "missing_await",
                    "severity": "high",
                    "description": f"Async function '{func_name}' called without await",
                    "suggestion": f"Add 'await' before {func_name}() call"
                })

        return findings

    def _check_js_promise_issues(self, code: str) -> List[Dict]:
        findings = []

        # Unhandled promise rejections
        if re.search(r'new Promise\(', code) and not re.search(r'\.catch\(|try\s*\{', code):
            findings.append({
                "type": "unhandled_rejection",
                "severity": "high",
                "description": "Promise without .catch() handler",
                "suggestion": "Add .catch() handler or use try/catch with async/await"
            })

        # async in forEach (doesn't await)
        if re.search(r'\.forEach\(\s*async', code):
            findings.append({
                "type": "async_foreach",
                "severity": "critical",
                "description": "async callback in .forEach() - promises are not awaited",
                "suggestion": "Use for...of loop with await, or Promise.all(items.map(async ...))"
            })

        # Race condition with shared state
        if re.search(r'let\s+\w+\s*=', code) and re.search(r'Promise\.all', code):
            findings.append({
                "type": "promise_race",
                "severity": "medium",
                "description": "Shared mutable variable with Promise.all - potential race condition",
                "suggestion": "Use pure functions that return values instead of mutating shared state"
            })

        return findings

    def _check_js_race_conditions(self, code: str) -> List[Dict]:
        findings = []

        # setState in useEffect without cleanup
        if re.search(r'useEffect.*?setState', code, re.DOTALL):
            if not re.search(r'return\s*\(\)\s*=>|return\s*function', code):
                findings.append({
                    "type": "useeffect_cleanup",
                    "severity": "high",
                    "description": "setState in useEffect without cleanup - can cause memory leak",
                    "suggestion": "Add cleanup function to useEffect return"
                })

        return findings

    def _check_shared_mutable_state(self, code: str) -> List[Dict]:
        findings = []

        # Class-level mutable defaults
        if re.search(r'class\s+\w+.*?:\s*\n(?:\s+.*\n)*?\s+\w+\s*=\s*(?:\[\]|\{\}|set\(\))', code):
            findings.append({
                "type": "mutable_class_default",
                "severity": "high",
                "description": "Mutable class-level default - shared across all instances",
                "suggestion": "Initialize in __init__ instead, or use immutable types"
            })

        return findings

    def _check_lock_ordering(self, code: str) -> List[Dict]:
        findings = []

        # Nested locks (potential deadlock)
        lock_pattern = re.findall(r'with\s+(\w+).*?:\s*\n.*?with\s+(\w+)', code, re.DOTALL)
        if len(lock_pattern) > 0:
            findings.append({
                "type": "nested_locks",
                "severity": "high",
                "description": "Nested lock acquisition - potential deadlock if order varies",
                "suggestion": "Always acquire locks in consistent order, or use single lock"
            })

        return findings

    def _recommendations(self, findings: List[Dict]) -> List[str]:
        recs = []
        types = set(f["type"] for f in findings)

        if "unsafe_global" in types:
            recs.append("Replace global mutable state with dependency injection or thread-local storage")
        if "blocking_in_async" in types or "blocking_http_in_async" in types:
            recs.append("Audit all async functions for blocking calls - use async-native libraries")
        if "async_foreach" in types:
            recs.append("Replace .forEach(async) with for...of + await or Promise.all(map())")
        if "nested_locks" in types:
            recs.append("Document and enforce lock ordering to prevent deadlocks")

        return recs
