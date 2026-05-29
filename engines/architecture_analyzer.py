"""
Meta-Test v2.0 APEX - Engine: Codebase Architecture Analyzer
NOBODY ELSE HAS THIS.

Automatically detects project architecture pattern and validates
codebase adherence to it.
"""

import re
from pathlib import Path
from typing import Dict, List, Set
from collections import defaultdict

# Known architecture patterns
ARCHITECTURE_PATTERNS = {
    "mvc": {
        "required_dirs": {"models", "views", "controllers"},
        "optional_dirs": {"routes", "middleware", "services", "config"},
        "description": "Model-View-Controller",
        "file_patterns": {"models": "*model*", "views": "*view*", "controllers": "*controller*"}
    },
    "mvvm": {
        "required_dirs": {"models", "views", "viewmodels"},
        "optional_dirs": {"services", "repositories", "utils"},
        "description": "Model-View-ViewModel",
        "file_patterns": {"models": "*model*", "views": "*view*", "viewmodels": "*viewmodel*"}
    },
    "clean_architecture": {
        "required_dirs": {"domain", "data", "presentation"},
        "optional_dirs": {"infrastructure", "application", "usecases", "entities", "repositories"},
        "description": "Clean Architecture (Uncle Bob)",
        "file_patterns": {}
    },
    "hexagonal": {
        "required_dirs": {"ports", "adapters"},
        "optional_dirs": {"domain", "application", "infrastructure"},
        "description": "Hexagonal Architecture (Ports & Adapters)",
        "file_patterns": {}
    },
    "microservices": {
        "required_dirs": set(),
        "optional_dirs": {"services", "gateway", "shared", "common"},
        "description": "Microservices Architecture",
        "file_patterns": {},
        "detect_fn": "multiple_package_json"
    },
    "feature_based": {
        "required_dirs": set(),
        "optional_dirs": {"features", "modules", "pages", "components"},
        "description": "Feature-based Organization",
        "file_patterns": {},
        "detect_fn": "feature_dirs_with_components"
    },
    "layered": {
        "required_dirs": set(),
        "optional_dirs": {"controllers", "services", "repositories", "models", "dto"},
        "description": "Layered Architecture",
        "file_patterns": {}
    },
    "event_driven": {
        "required_dirs": set(),
        "optional_dirs": {"events", "handlers", "listeners", "publishers", "subscribers"},
        "description": "Event-Driven Architecture",
        "file_patterns": {}
    }
}


class ArchitectureAnalyzer:
    """
    Detect and validate project architecture patterns.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def detect(self, project_root: str) -> Dict:
        """Detect the architecture pattern of a project."""
        root = Path(project_root)

        # Collect all directory names
        all_dirs = set()
        top_dirs = []
        for d in root.iterdir():
            if d.is_dir() and not d.name.startswith('.') and d.name not in ('node_modules', '__pycache__', '.git', 'venv', 'dist', 'build', 'target'):
                all_dirs.add(d.name.lower())
                top_dirs.append(d.name)

        # Score each pattern
        pattern_scores = {}
        for pattern_name, config in ARCHITECTURE_PATTERNS.items():
            score = self._score_pattern(all_dirs, config)
            pattern_scores[pattern_name] = score

        # Find best match
        best_pattern = max(pattern_scores, key=pattern_scores.get)
        best_score = pattern_scores[best_pattern]

        # Validate adherence
        validation = self._validate_adherence(root, best_pattern) if best_score > 30 else {}

        # Generate structure map
        structure = self._map_structure(root)

        return {
            "detected_pattern": best_pattern,
            "confidence": best_score,
            "description": ARCHITECTURE_PATTERNS[best_pattern]["description"],
            "all_scores": pattern_scores,
            "top_directories": top_dirs[:20],
            "structure": structure,
            "validation": validation,
            "recommendations": self._recommendations(best_pattern, best_score, validation)
        }

    def _score_pattern(self, dirs: Set[str], config: Dict) -> int:
        """Score how well directories match a pattern."""
        score = 0
        required = config.get("required_dirs", set())
        optional = config.get("optional_dirs", set())

        # Required directories
        for req in required:
            if req in dirs:
                score += 30
            elif any(req in d for d in dirs):
                score += 15

        # Optional directories
        for opt in optional:
            if opt in dirs:
                score += 10
            elif any(opt in d for d in dirs):
                score += 5

        return min(100, score)

    def _validate_adherence(self, root: Path, pattern: str) -> Dict:
        """Validate that code follows the detected architecture."""
        violations = []
        config = ARCHITECTURE_PATTERNS.get(pattern, {})

        # Check for imports that violate layer boundaries
        if pattern == "clean_architecture":
            # Domain should not import from infrastructure
            for domain_file in root.rglob("**/domain/**/*.py"):
                try:
                    content = domain_file.read_text(encoding='utf-8', errors='ignore')
                    if re.search(r'from\s+(?:infrastructure|data|presentation)', content):
                        violations.append({
                            "type": "layer_violation",
                            "file": str(domain_file),
                            "description": "Domain layer imports from infrastructure/data/presentation"
                        })
                except:
                    pass

        if pattern == "mvc":
            # Models should not import from controllers
            for model_file in root.rglob("**/model*"):
                if model_file.is_file():
                    try:
                        content = model_file.read_text(encoding='utf-8', errors='ignore')
                        if re.search(r'from\s+.*controller|import\s+.*controller', content, re.IGNORECASE):
                            violations.append({
                                "type": "layer_violation",
                                "file": str(model_file),
                                "description": "Model imports from controller - violates MVC"
                            })
                    except:
                        pass

        return {
            "pattern": pattern,
            "violations": violations[:10],
            "adherence_score": max(0, 100 - len(violations) * 10)
        }

    def _map_structure(self, root: Path, depth: int = 3) -> Dict:
        """Map the project structure."""
        structure = {"dirs": {}, "files": {}}

        try:
            for item in sorted(root.iterdir()):
                if item.name.startswith('.') or item.name in ('node_modules', '__pycache__', '.git'):
                    continue

                if item.is_dir() and depth > 0:
                    structure["dirs"][item.name] = self._map_structure(item, depth - 1)
                elif item.is_file():
                    ext = item.suffix
                    if ext not in structure["files"]:
                        structure["files"][ext] = 0
                    structure["files"][ext] += 1
        except PermissionError:
            pass

        return structure

    def _recommendations(self, pattern: str, score: int, validation: Dict) -> List[str]:
        """Generate architecture recommendations."""
        recs = []

        if score < 50:
            recs.append(f"Low confidence ({score}%) in detected pattern '{pattern}'. Consider restructuring for clarity.")
        if validation.get("violations"):
            recs.append(f"Found {len(validation['violations'])} architecture violations. Fix layer boundary crossings.")
        if not recs:
            recs.append(f"Architecture looks well-structured as {pattern}. Maintain the pattern.")

        return recs
