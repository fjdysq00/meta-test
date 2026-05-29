"""
Meta-Test v2.0 APEX - Engine: Internationalization (i18n) Readiness Checker
NOBODY ELSE HAS THIS.

Checks code for i18n readiness - one of the most common pain points
when scaling software internationally.
"""

import re
from typing import Dict, List

class I18nEngine:
    """
    Check code for internationalization readiness.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze(self, code: str, language: str = "auto") -> Dict:
        """Analyze code for i18n issues."""
        findings = []

        # Hardcoded strings in UI code
        findings.extend(self._check_hardcoded_strings(code, language))

        # Date/time formatting
        findings.extend(self._check_date_formatting(code))

        # Number formatting
        findings.extend(self._check_number_formatting(code))

        # Text direction (LTR/RTL)
        findings.extend(self._check_text_direction(code))

        # Character encoding
        findings.extend(self._check_encoding(code))

        # Pluralization
        findings.extend(self._check_pluralization(code))

        critical = sum(1 for f in findings if f["severity"] == "critical")
        high = sum(1 for f in findings if f["severity"] == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "i18n_readiness_score": max(0, 100 - critical * 10 - high * 5 - (len(findings) - critical - high) * 2),
            "findings": findings,
            "recommendations": self._recommendations(findings)
        }

    def _check_hardcoded_strings(self, code: str, language: str) -> List[Dict]:
        findings = []

        # React/JSX hardcoded strings (user-facing text not in translation function)
        jsx_text = re.findall(r'>([A-Z][a-z]+(?:\s+[a-z]+)*)<', code)
        for text in jsx_text:
            if len(text) > 3 and not text.startswith('{'):
                findings.append({
                    "type": "hardcoded_string",
                    "severity": "high",
                    "location": f"JSX text: \"{text}\"",
                    "suggestion": f"Wrap in translation function: t('{text}')"
                })

        # Python hardcoded strings in print/logging
        for pattern, desc in [
            (r'print\(["\']([A-Z][^"\']{5,})["\']\)', "print statement"),
            (r'logging\.\w+\(["\']([A-Z][^"\']{5,})["\']\)', "logging call"),
            (r'return\s*(?:jsonify|JsonResponse)\s*\(\s*\{[^}]*["\']([A-Z][^"\']{5,})["\']', "API response message"),
        ]:
            matches = re.findall(pattern, code)
            for text in matches:
                if not any(skip in text.lower() for skip in ['http', 'url', 'path', 'key', 'id', 'debug']):
                    findings.append({
                        "type": "hardcoded_string",
                        "severity": "medium",
                        "location": f"{desc}: \"{text}\"",
                        "suggestion": "Move to translation file for i18n"
                    })

        return findings

    def _check_date_formatting(self, code: str) -> List[Dict]:
        findings = []

        # Hardcoded date formats
        if re.search(r'strftime\(["\']%[mdYy]', code):
            findings.append({
                "type": "date_format",
                "severity": "high",
                "location": "Hardcoded strftime format",
                "suggestion": "Use locale-aware date formatting (Intl.DateTimeFormat or babel.dates)"
            })

        if re.search(r'\.toLocaleString\(\)|\.toLocaleDateString\(\)', code):
            if not re.search(r'\.toLocale\w+\(\s*[\'"]\w+-\w+', code):
                findings.append({
                    "type": "date_format",
                    "severity": "medium",
                    "location": "toLocaleString without explicit locale",
                    "suggestion": "Pass locale explicitly: toLocaleDateString('en-US')"
                })

        # Hardcoded month/day names
        if re.search(r'(?:January|February|March|April|May|June|July|August|September|October|November|December)', code):
            findings.append({
                "type": "date_format",
                "severity": "high",
                "location": "Hardcoded month names",
                "suggestion": "Use locale-aware month names via Intl.DateTimeFormat"
            })

        return findings

    def _check_number_formatting(self, code: str) -> List[Dict]:
        findings = []

        # Hardcoded currency symbols
        if re.search(r'["\']\$[\d,.]+|["\']€[\d,.]+|["\']£[\d,.]+', code):
            findings.append({
                "type": "currency",
                "severity": "high",
                "location": "Hardcoded currency symbol",
                "suggestion": "Use Intl.NumberFormat with style: 'currency'"
            })

        # Hardcoded decimal separators
        if re.search(r'\d{1,3},\d{3}(?:\.\d+)?', code) or re.search(r'\d{1,3}\.\d{3}(?:,\d+)?', code):
            findings.append({
                "type": "number_format",
                "severity": "medium",
                "location": "Hardcoded number formatting",
                "suggestion": "Use Intl.NumberFormat for locale-aware number formatting"
            })

        return findings

    def _check_text_direction(self, code: str) -> List[Dict]:
        findings = []

        # CSS with hardcoded left/right (should use start/end)
        css_patterns = [
            (r'text-align:\s*(?:left|right)', "Use text-align: start/end instead of left/right"),
            (r'margin-left:|margin-right:|padding-left:|padding-right:', "Use margin-inline-start/end, padding-inline-start/end"),
            (r'float:\s*(?:left|right)', "Use logical properties for float"),
        ]

        for pattern, suggestion in css_patterns:
            if re.search(pattern, code):
                findings.append({
                    "type": "text_direction",
                    "severity": "medium",
                    "location": re.search(pattern, code).group(),
                    "suggestion": suggestion
                })

        return findings

    def _check_encoding(self, code: str) -> List[Dict]:
        findings = []

        # Missing UTF-8 encoding declaration
        if 'é' in code or 'ü' in code or '中' in code:
            if not re.search(r'encoding.*utf-?8|charset.*utf-?8|# -\*-\s*coding:\s*utf-?8', code, re.IGNORECASE):
                findings.append({
                    "type": "encoding",
                    "severity": "medium",
                    "location": "Non-ASCII characters without explicit encoding declaration",
                    "suggestion": "Add # -*- coding: utf-8 -*- or ensure UTF-8 in file headers"
                })

        return findings

    def _check_pluralization(self, code: str) -> List[Dict]:
        findings = []

        # Simple pluralization via ternary
        if re.search(r'\?\s*.s.\s*:\s*..|if.*count\s*(?:!=|==|>|<)\s*1.*\+\s*.s', code):
            findings.append({
                "type": "pluralization",
                "severity": "high",
                "location": "Naive pluralization (English-only)",
                "suggestion": "Use ICU message format or i18n library plural rules (many languages have complex plurals)"
            })

        # String concatenation for user messages
        if re.search(r'["\'][^"\']*\s*["\']?\s*\+\s*(?:str\(|\.toString|num|count|len)', code):
            findings.append({
                "type": "string_concat",
                "severity": "medium",
                "location": "String concatenation for user-facing message",
                "suggestion": "Use parameterized translation: t('items_count', {count: 5})"
            })

        return findings

    def _recommendations(self, findings: List[Dict]) -> List[str]:
        recs = []
        types = set(f["type"] for f in findings)

        if "hardcoded_string" in types:
            recs.append("Extract all user-facing strings to translation files (JSON/YAML per locale)")
        if "date_format" in types:
            recs.append("Use Intl.DateTimeFormat (JS) or babel.dates (Python) for locale-aware dates")
        if "currency" in types:
            recs.append("Use Intl.NumberFormat with style:'currency' and locale-specific formatting")
        if "text_direction" in types:
            recs.append("Use CSS logical properties (start/end instead of left/right) for RTL support")
        if "pluralization" in types:
            recs.append("Use ICU message format for proper pluralization (6 plural forms in Arabic, 3 in Polish, etc.)")

        if not recs:
            recs.append("Code looks i18n-ready! Consider testing with pseudo-localization.")

        return recs
