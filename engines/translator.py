"""
Meta-Test v2.0 APEX - Engine: Code Translation Helper
NOBODY ELSE HAS THIS.

Helps translate code between programming languages with
idiomatic patterns for each target language.
"""

import re
from typing import Dict, List

# Language-specific idiomatic patterns
IDIOMS = {
    "python_to_javascript": {
        "patterns": [
            (r'(\w+)\s*=\s*\[([^\]]+)\s+for\s+(\w+)\s+in\s+(\w+)(?:\s+if\s+([^\]]+))?\]',
             lambda m: f'const {m.group(1)} = {m.group(4)}.filter({m.group(3)} => {m.group(5) or "true"}).map({m.group(3)} => {m.group(2)})'),
            (r'(\w+)\s*=\s*\{([^:]+):\s*([^}]+)\s+for\s+(\w+)\s+in\s+(\w+)\}',
             lambda m: f'const {m.group(1)} = Object.fromEntries({m.group(5)}.map({m.group(4)} => [{m.group(2)}, {m.group(3)}]))'),
            (r'def\s+(\w+)\(([^)]*)\)\s*->\s*(\w+):', r'function \1(\2): \3'),
            (r'(\w+)\s*:\s*(\w+)\s*=\s*(.+)', r'let \1: \2 = \3'),
            (r'print\(([^)]+)\)', r'console.log(\1)'),
            (r'len\(([^)]+)\)', r'\1.length'),
            (r'(\w+)\.append\(([^)]+)\)', r'\1.push(\2)'),
            (r'True', 'true'),
            (r'False', 'false'),
            (r'None', 'null'),
            (r'elif', 'else if'),
            (r'(\w+)\s+not\s+in\s+(\w+)', r'!\2.includes(\1)'),
            (r'(\w+)\s+in\s+(\w+)', r'\2.includes(\1)'),
            (r'#\s*(.+)', r'// \1'),
        ],
        "notes": "Python → JavaScript/TypeScript"
    },
    "javascript_to_python": {
        "patterns": [
            (r'const\s+(\w+)\s*=\s*\[(.+)\]\.map\((.+)\)', r'\1 = [\3 for x in \2]'),
            (r'console\.log\(([^)]+)\)', r'print(\1)'),
            (r'\.length', r'len()'),
            (r'\.push\(([^)]+)\)', r'.append(\1)'),
            (r'===\s*true', r'is True'),
            (r'===\s*false', r'is False'),
            (r'===\s*null', r'is None'),
            (r'!==', '!='),
            (r'===', '=='),
            (r'else\s+if', 'elif'),
            (r'!\w+\.includes\(([^)]+)\)', r'\1 not in '),
            (r'true', 'True'),
            (r'false', 'False'),
            (r'null', 'None'),
            (r'//\s*(.+)', r'# \1'),
        ],
        "notes": "JavaScript → Python"
    }
}


class TranslationEngine:
    """
    Help translate code between languages with idiomatic patterns.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def translate(self, code: str, source: str, target: str) -> Dict:
        """Translate code between languages."""
        key = f"{source}_to_{target}"

        if key not in IDIOMS:
            return {
                "error": f"Translation {source} → {target} not supported",
                "supported": list(IDIOMS.keys())
            }

        idioms = IDIOMS[key]
        translated = code
        changes = []

        for pattern, replacement in idioms["patterns"]:
            if callable(replacement):
                # Lambda replacement
                for match in re.finditer(pattern, translated):
                    try:
                        new_text = replacement(match)
                        changes.append({
                            "original": match.group(0),
                            "translated": new_text,
                            "line": translated[:match.start()].count('\n') + 1
                        })
                        translated = translated[:match.start()] + new_text + translated[match.end():]
                    except Exception:
                        continue
            else:
                # Regex replacement
                before = translated
                translated = re.sub(pattern, replacement, translated)
                if translated != before:
                    changes.append({
                        "pattern": pattern,
                        "replacement": replacement
                    })

        return {
            "source_language": source,
            "target_language": target,
            "translated_code": translated,
            "changes_made": len(changes),
            "changes": changes[:20],
            "notes": idioms["notes"],
            "confidence": "medium" if changes else "low",
            "recommendation": "Review the translation carefully - automated translation is a starting point, not a final product"
        }

    def suggest_idioms(self, code: str, target_language: str) -> List[Dict]:
        """Suggest idiomatic improvements for code in target language."""
        suggestions = []

        if target_language == "python":
            # Suggest list comprehensions
            if re.search(r'result\s*=\s*\[\]\s*\n\s+for\s+\w+\s+in\s+', code):
                suggestions.append({
                    "pattern": "Loop with append",
                    "suggestion": "Use list comprehension: [f(x) for x in items]",
                    "idiomatic": True
                })
            # Suggest context managers
            if re.search(r'open\([^)]+\)(?!\s*as)', code):
                suggestions.append({
                    "pattern": "File open without context manager",
                    "suggestion": "Use 'with open(...) as f:' for automatic cleanup",
                    "idiomatic": True
                })
            # Suggest walrus operator
            if re.search(r'(\w+)\s*=\s*(.+)\s*\n\s+if\s+\1', code):
                suggestions.append({
                    "pattern": "Assign then test",
                    "suggestion": "Use walrus operator: if (x := expr):",
                    "idiomatic": True
                })

        elif target_language in ("javascript", "typescript"):
            # Suggest optional chaining
            if re.search(r'if\s*\(\s*\w+\s*&&\s*\w+\.\w+\s*&&\s*\w+\.\w+\.\w+', code):
                suggestions.append({
                    "pattern": "Nested null checks",
                    "suggestion": "Use optional chaining: obj?.nested?.property",
                    "idiomatic": True
                })
            # Suggest nullish coalescing
            if re.search(r'(\w+)\s*\?\s*\1\s*:\s*(.+)', code):
                suggestions.append({
                    "pattern": "Ternary for null check",
                    "suggestion": "Use nullish coalescing: value ?? default",
                    "idiomatic": True
                })
            # Suggest template literals
            if re.search(r"['\"].*\+\s*\w+\s*\+\s*['\"]", code):
                suggestions.append({
                    "pattern": "String concatenation",
                    "suggestion": "Use template literals: `text ${variable}`",
                    "idiomatic": True
                })

        return suggestions
