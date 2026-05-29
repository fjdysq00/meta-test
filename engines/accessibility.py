"""
Meta-Test v2.0 APEX - Engine: Accessibility Checker (a11y)
NOBODY ELSE HAS THIS.

Checks generated UI code for accessibility issues.
Critical for compliance (ADA, WCAG) and inclusive design.
"""

import re
from typing import Dict, List

class AccessibilityEngine:
    """
    Check UI code for accessibility (a11y) compliance.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    WCAG_RULES = {
        "img_alt": {
            "pattern": r'<img(?![^>]*alt=)[^>]*>',
            "severity": "critical",
            "wcag": "1.1.1",
            "description": "Image without alt attribute",
            "fix": "Add alt=\"description\" to all <img> tags"
        },
        "button_no_label": {
            "pattern": r'<button(?:\s[^>]*)?>(?:\s*<[^>]+>\s*)*</button>',
            "severity": "high",
            "wcag": "4.1.2",
            "description": "Button without accessible label",
            "fix": "Add aria-label or visible text content to button"
        },
        "missing_lang": {
            "pattern": r'<html(?![^>]*lang=)[^>]*>',
            "severity": "high",
            "wcag": "3.1.1",
            "description": "HTML without lang attribute",
            "fix": "Add lang=\"en\" (or appropriate language) to <html> tag"
        },
        "color_only_info": {
            "pattern": r'color:\s*(?:red|green|#(?:f00|0f0|ff0000|00ff00))',
            "severity": "medium",
            "wcag": "1.4.1",
            "description": "Information conveyed by color alone",
            "fix": "Add text labels, icons, or patterns in addition to color"
        },
        "missing_heading": {
            "pattern": r'<div[^>]*class=["\'][^"\']*(?:title|header|heading)[^"\']*["\'][^>]*>',
            "severity": "medium",
            "wcag": "1.3.1",
            "description": "Visual heading not marked up as heading",
            "fix": "Use <h1>-<h6> tags instead of styled divs for headings"
        },
        "small_touch_target": {
            "pattern": r'(?:width|height|min-width|min-height):\s*(?:[1-3]\d|[1-9])px',
            "severity": "medium",
            "wcag": "2.5.5",
            "description": "Touch target smaller than 44x44px",
            "fix": "Ensure interactive elements are at least 44x44 pixels"
        },
        "missing_form_label": {
            "pattern": r'<input(?![^>]*(?:aria-label|id=))[^>]*>',
            "severity": "high",
            "wcag": "1.3.1",
            "description": "Form input without label",
            "fix": "Add <label for=\"id\"> or aria-label to input"
        },
        "autofocus": {
            "pattern": r'autofocus',
            "severity": "medium",
            "wcag": "2.4.3",
            "description": "Autofocus can disorient screen reader users",
            "fix": "Avoid autofocus or use carefully with skip links"
        },
        "missing_skip_link": {
            "pattern": r'<nav',
            "severity": "low",
            "wcag": "2.4.1",
            "description": "Navigation without skip link",
            "fix": "Add skip-to-content link before navigation"
        },
        "positive_tabindex": {
            "pattern": r'tabindex=["\'][1-9]',
            "severity": "high",
            "wcag": "2.4.3",
            "description": "Positive tabindex disrupts natural tab order",
            "fix": "Use tabindex=\"0\" or \"-1\" only. Never use positive values"
        }
    }

    ARIA_RULES = {
        "invalid_aria": {
            "pattern": r'aria-(?!label|labelledby|describedby|hidden|expanded|controls|live|role|checked|disabled|selected|pressed|current|busy|relevant|atomic|multiline|valuemin|valuemax|valuenow|haspopup|modal|roledescription|orientation|level|posinset|setsize|colcount|rowcount|colindex|rowindex|colspan|rowspan|autocomplete|errormessage|invalid|maxlength|minlength|placeholder|readonly|required)\w+',
            "severity": "medium",
            "description": "Potentially invalid ARIA attribute"
        }
    }

    def check_html(self, code: str) -> Dict:
        """Check HTML/JSX/TSX for accessibility issues."""
        findings = []

        for rule_name, rule in self.WCAG_RULES.items():
            matches = list(re.finditer(rule["pattern"], code, re.IGNORECASE))
            for match in matches:
                line = code[:match.start()].count('\n') + 1
                findings.append({
                    "rule": rule_name,
                    "wcag": rule["wcag"],
                    "severity": rule["severity"],
                    "description": rule["description"],
                    "fix": rule["fix"],
                    "line": line,
                    "match": match.group()[:60]
                })

        # Check React-specific a11y
        findings.extend(self._check_react_a11y(code))

        critical = sum(1 for f in findings if f["severity"] == "critical")
        high = sum(1 for f in findings if f["severity"] == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "wcag_score": max(0, 100 - critical * 15 - high * 8),
            "findings": findings,
            "compliance_level": "AAA" if len(findings) == 0 else "AA" if critical == 0 and high <= 2 else "A" if critical == 0 else "FAIL"
        }

    def _check_react_a11y(self, code: str) -> List[Dict]:
        """Check React-specific accessibility patterns."""
        findings = []

        # onClick without onKeyDown
        onclick_elements = re.findall(r'<\w+[^>]*onClick={[^}]+}[^>]*>', code)
        for elem in onclick_elements:
            if 'onKeyDown' not in elem and 'onKeyPress' not in elem and 'role=' not in elem:
                findings.append({
                    "rule": "keyboard_accessible",
                    "wcag": "2.1.1",
                    "severity": "high",
                    "description": "onClick handler without keyboard support",
                    "fix": "Add onKeyDown handler or use <button> element",
                    "line": 0,
                    "match": elem[:60]
                })

        # dangerouslySetInnerHTML
        if 'dangerouslySetInnerHTML' in code:
            findings.append({
                "rule": "xss_a11y",
                "wcag": "4.1.1",
                "severity": "high",
                "description": "dangerouslySetInnerHTML can inject inaccessible content",
                "fix": "Ensure injected HTML is accessible and sanitized",
                "line": 0,
                "match": "dangerouslySetInnerHTML"
            })

        # Missing key prop in lists
        list_render = re.findall(r'\.map\(\s*\([^)]*\)\s*=>\s*(?:<)', code)
        for render in list_render:
            if 'key=' not in render:
                findings.append({
                    "rule": "list_key",
                    "wcag": "1.3.1",
                    "severity": "medium",
                    "description": "List item without key prop - affects screen reader navigation",
                    "fix": "Add unique key prop to list items",
                    "line": 0,
                    "match": render[:60]
                })

        return findings

    def suggest_fixes(self, findings: List[Dict]) -> List[Dict]:
        """Generate specific fix suggestions for each finding."""
        suggestions = []
        for f in findings:
            suggestions.append({
                "issue": f["description"],
                "wcag": f["wcag"],
                "priority": f["severity"],
                "fix": f.get("fix", "Review manually"),
                "code_example": self._get_fix_example(f["rule"])
            })
        return suggestions

    def _get_fix_example(self, rule: str) -> str:
        examples = {
            "img_alt": '<img src="logo.png" alt="Company Logo">',
            "button_no_label": '<button aria-label="Close dialog">X</button>',
            "missing_form_label": '<label for="email">Email</label>\n<input id="email" type="email">',
            "missing_lang": '<html lang="en">',
            "positive_tabindex": '<div tabindex="0">Focusable</div>',
            "missing_heading": '<h2>Section Title</h2> <!-- instead of styled div -->',
        }
        return examples.get(rule, "See WCAG documentation for fix")
