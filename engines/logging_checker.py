"""
Meta-Test v2.0 APEX - Engine: Logging & Observability Checker
NOBODY ELSE HAS THIS.

Checks logging patterns for production readiness.
Good logs are the difference between minutes and days of debugging.
"""

import re
from typing import Dict, List

class LoggingEngine:
    """
    Check logging patterns for production observability.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze(self, code: str, language: str = "auto") -> Dict:
        findings = []

        findings.extend(self._check_log_levels(code))
        findings.extend(self._check_sensitive_data_in_logs(code))
        findings.extend(self._check_log_context(code))
        findings.extend(self._check_error_handling_logging(code))
        findings.extend(self._check_structured_logging(code))
        findings.extend(self._check_log_performance(code))

        critical = sum(1 for f in findings if f["severity"] == "critical")
        high = sum(1 for f in findings if f["severity"] == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "logging_score": max(0, 100 - critical * 15 - high * 8),
            "findings": findings,
            "maturity_level": self._maturity_level(findings)
        }

    def _check_log_levels(self, code: str) -> List[Dict]:
        findings = []

        # Debug/info left in production code
        if re.search(r'console\.log\(', code):
            count = len(re.findall(r'console\.log\(', code))
            findings.append({
                "type": "console_log",
                "severity": "high",
                "count": count,
                "description": f"{count} console.log() statements - use proper logger",
                "suggestion": "Replace with structured logger (winston, pino, bunyan)"
            })

        # Print statements in production Python
        if re.search(r'^print\(', code, re.MULTILINE):
            count = len(re.findall(r'^print\(', code, re.MULTILINE))
            findings.append({
                "type": "print_statement",
                "severity": "high",
                "count": count,
                "description": f"{count} print() statements - use logging module",
                "suggestion": "Replace with logging.info/debug/warning/error"
            })

        # Log level in loop
        if re.search(r'for\s+.*?:\s*\n\s+.*?(?:log|print|console)\.\w+\(', code, re.DOTALL):
            findings.append({
                "type": "log_in_loop",
                "severity": "medium",
                "description": "Logging inside loop - may flood logs",
                "suggestion": "Log summary outside loop, or sample/rate-limit log calls"
            })

        # All logs at same level
        levels_found = set()
        for level in ['debug', 'info', 'warning', 'error', 'critical']:
            if re.search(rf'(?:log\.|logging\.|console\.){level}\(', code, re.IGNORECASE):
                levels_found.add(level)
        if levels_found and len(levels_found) == 1:
            findings.append({
                "type": "single_level",
                "severity": "medium",
                "description": f"All logging at '{list(levels_found)[0]}' level",
                "suggestion": "Use appropriate levels: debug for development, info for operations, warning for recoverable issues, error for failures"
            })

        return findings

    def _check_sensitive_data_in_logs(self, code: str) -> List[Dict]:
        findings = []

        sensitive_patterns = [
            (r'log.*password|print.*password|console.*password', "password"),
            (r'log.*token|print.*token|console.*token', "token/secret"),
            (r'log.*api.?key|print.*api.?key', "API key"),
            (r'log.*credit.?card|log.*ssn|log.*social.?security', "PII"),
            (r'log.*request\.body|log.*req\.body', "request body (may contain sensitive data)"),
        ]

        for pattern, data_type in sensitive_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                findings.append({
                    "type": "sensitive_in_logs",
                    "severity": "critical",
                    "description": f"Logging {data_type} - SECURITY RISK",
                    "suggestion": f"Remove {data_type} from log output, use redaction/masking"
                })

        return findings

    def _check_log_context(self, code: str) -> List[Dict]:
        findings = []

        # Error logging without stack trace
        if re.search(r'(?:logging\.error|console\.error|log\.error)\(\s*["\'][^"\']+["\']\s*\)', code):
            if not re.search(r'exc_info|stacktrace|stack_trace|traceback|\.stack', code):
                findings.append({
                    "type": "no_stack_trace",
                    "severity": "high",
                    "description": "Error logging without stack trace",
                    "suggestion": "Add exc_info=True (Python) or err.stack (JS) to error logs"
                })

        # Logging without correlation/request ID
        if re.search(r'log(?:ging)?\.(?:info|error|warning)\(', code):
            if not re.search(r'request.?id|trace.?id|correlation.?id|request_id|trace_id', code, re.IGNORECASE):
                findings.append({
                    "type": "no_correlation_id",
                    "severity": "medium",
                    "description": "Logging without request/trace correlation ID",
                    "suggestion": "Add request_id or trace_id to all log entries for distributed tracing"
                })

        return findings

    def _check_error_handling_logging(self, code: str) -> List[Dict]:
        findings = []

        # Empty except with pass
        if re.search(r'except.*?:\s*\n\s*pass', code):
            count = len(re.findall(r'except.*?:\s*\n\s*pass', code))
            findings.append({
                "type": "silent_exception",
                "severity": "critical",
                "description": f"{count} silent exception(s) - errors swallowed without logging",
                "suggestion": "At minimum, log the exception: logging.exception('...')"
            })

        # Catch-all without logging
        if re.search(r'catch\s*\(\s*\w*\s*\)\s*\{[^}]*\}', code):
            for match in re.finditer(r'catch\s*\(\s*\w*\s*\)\s*\{([^}]*)\}', code):
                body = match.group(1)
                if not re.search(r'log|console|throw|rethrow|re-throw', body):
                    findings.append({
                        "type": "silent_catch",
                        "severity": "high",
                        "description": "Empty catch block without logging",
                        "suggestion": "Log the error or re-throw"
                    })

        return findings

    def _check_structured_logging(self, code: str) -> List[Dict]:
        findings = []

        # String concatenation in logs
        if re.search(r'log(?:ging)?\.\w+\(\s*["\'][^"\']*\s*["\']?\s*\+\s*str\(', code):
            findings.append({
                "type": "unstructured",
                "severity": "medium",
                "description": "String concatenation in log calls",
                "suggestion": "Use structured logging with key-value pairs: logger.info('event', user_id=123)"
            })

        # f-string in logs (Python) - actually fine but check for structured alternative
        if re.search(r'log(?:ging)?\.\w+\(\s*f["\']', code):
            findings.append({
                "type": "fstring_log",
                "severity": "low",
                "description": "f-string in log call - consider structured logging",
                "suggestion": "For log aggregation, use: logger.info('event', key=value) instead of f-strings"
            })

        return findings

    def _check_log_performance(self, code: str) -> List[Dict]:
        findings = []

        # Expensive operations in log calls
        if re.search(r'log.*?\.json\(\)|log.*?JSON\.stringify|log.*?str\(.*?\)', code, re.IGNORECASE):
            findings.append({
                "type": "expensive_log",
                "severity": "medium",
                "description": "Expensive serialization in log call",
                "suggestion": "Check log level before serialization: if logger.isEnabledFor(logging.DEBUG):"
            })

        return findings

    def _maturity_level(self, findings: List[Dict]) -> Dict:
        types = set(f["type"] for f in findings)
        critical = sum(1 for f in findings if f["severity"] == "critical")

        if critical > 0:
            return {"level": 1, "name": "Ad-hoc", "description": "Logging is unreliable and may leak sensitive data"}
        elif "console_log" in types or "print_statement" in types:
            return {"level": 2, "name": "Basic", "description": "Using console.log/print instead of proper logger"}
        elif "unstructured" in types or "single_level" in types:
            return {"level": 3, "name": "Standard", "description": "Has logger but needs structured logging and proper levels"}
        elif "no_correlation_id" in types:
            return {"level": 4, "name": "Advanced", "description": "Good logging, missing distributed tracing"}
        else:
            return {"level": 5, "name": "Production-Ready", "description": "Structured logging with correlation, redaction, and proper levels"}
