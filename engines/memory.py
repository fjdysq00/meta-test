"""
Meta-Test v2.0 - Engine 6: Memory Engine
Sources: claude-mem (79k*) + ARIS Wiki (11k*) + ECC instinct (197k*)

Features:
- Instinct weight learning: adjust pattern weights from success/failure
- Typed memory relations: caused_by, fixes, related_to, prevents
- Cross-session persistence: JSON storage, no external DB
- Semantic search: keyword-based lightweight search
"""

import json
import hashlib
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict

MEMORY_DIR = Path.home() / ".claude" / "meta-test-results" / "memory"

# ============================================================
# Memory Types (inspired by ARIS Wiki typed relationships)
# ============================================================

RELATION_TYPES = [
    "caused_by", "fixes", "related_to", "prevents",
    "depends_on", "conflicts_with", "improves", "regression_of"
]

@dataclass
class Memory:
    id: str
    content: str
    memory_type: str  # "user", "feedback", "project", "reference", "instinct"
    created_at: str
    last_accessed: str
    access_count: int = 0
    confidence: float = 1.0  # Instinct confidence (0-1)
    tags: List[str] = field(default_factory=list)
    relations: Dict[str, List[str]] = field(default_factory=dict)  # relation_type -> [memory_ids]
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class InstinctPattern:
    pattern_id: str
    trigger: str  # What activates this instinct
    response: str  # What to do
    success_count: int = 0
    failure_count: int = 0
    weight: float = 1.0  # Learned weight
    last_updated: str = ""

    @property
    def success_rate(self) -> float:
        total = self.success_count + self.failure_count
        return self.success_count / total if total > 0 else 0.5

    def update(self, success: bool, learning_rate: float = 0.1):
        if success:
            self.success_count += 1
            self.weight = min(2.0, self.weight + learning_rate * (1 - self.weight))
        else:
            self.failure_count += 1
            self.weight = max(0.1, self.weight - learning_rate * self.weight)
        self.last_updated = datetime.now(timezone.utc).isoformat()


class MemoryEngine:
    """
    Persistent memory system with instinct learning and typed relations.
    Combines: claude-mem persistence + ARIS typed relations + ECC instinct learning
    """

    def __init__(self):
        self.memories: Dict[str, Memory] = {}
        self.instincts: Dict[str, InstinctPattern] = {}
        self._load()

    def _load(self):
        """Load memories from disk."""
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)

        mem_file = MEMORY_DIR / "memories.json"
        if mem_file.exists():
            try:
                with open(mem_file) as f:
                    data = json.load(f)
                for m in data.get("memories", []):
                    self.memories[m["id"]] = Memory(**m)
            except Exception:
                pass

        inst_file = MEMORY_DIR / "instincts.json"
        if inst_file.exists():
            try:
                with open(inst_file) as f:
                    data = json.load(f)
                for p in data.get("instincts", []):
                    self.instincts[p["pattern_id"]] = InstinctPattern(**p)
            except Exception:
                pass

    def save(self):
        """Persist memories to disk."""
        MEMORY_DIR.mkdir(parents=True, exist_ok=True)

        mem_data = {"memories": [asdict(m) for m in self.memories.values()]}
        with open(MEMORY_DIR / "memories.json", "w") as f:
            json.dump(mem_data, f, indent=2, default=str)

        inst_data = {"instincts": [asdict(i) for i in self.instincts.values()]}
        with open(MEMORY_DIR / "instincts.json", "w") as f:
            json.dump(inst_data, f, indent=2, default=str)

    def store(self, content: str, memory_type: str = "instinct",
              tags: List[str] = None, metadata: Dict = None) -> str:
        """Store a new memory."""
        mem_id = hashlib.md5(content.encode()).hexdigest()[:12]
        now = datetime.now(timezone.utc).isoformat()

        if mem_id in self.memories:
            self.memories[mem_id].access_count += 1
            self.memories[mem_id].last_accessed = now
            return mem_id

        self.memories[mem_id] = Memory(
            id=mem_id,
            content=content,
            memory_type=memory_type,
            created_at=now,
            last_accessed=now,
            access_count=1,
            tags=tags or [],
            metadata=metadata or {}
        )
        self.save()
        return mem_id

    def relate(self, mem_id1: str, mem_id2: str, relation_type: str):
        """Create a typed relationship between two memories."""
        if relation_type not in RELATION_TYPES:
            return
        if mem_id1 in self.memories and mem_id2 in self.memories:
            if relation_type not in self.memories[mem_id1].relations:
                self.memories[mem_id1].relations[relation_type] = []
            if mem_id2 not in self.memories[mem_id1].relations[relation_type]:
                self.memories[mem_id1].relations[relation_type].append(mem_id2)
            self.save()

    def search(self, query: str, limit: int = 5, min_confidence: float = 0.0) -> List[Memory]:
        """Semantic search using keyword matching with confidence filtering."""
        query_lower = query.lower()
        query_words = set(query_lower.split())

        scored = []
        for mem in self.memories.values():
            if mem.confidence < min_confidence:
                continue

            content_lower = mem.content.lower()
            content_words = set(content_lower.split())

            # Keyword overlap score
            overlap = query_words & content_words
            word_score = len(overlap) / max(len(query_words), 1)

            # Tag match bonus
            tag_score = sum(1 for t in mem.tags if t.lower() in query_lower) / max(len(mem.tags), 1)

            # Recency bonus (decay over time)
            try:
                created = datetime.fromisoformat(mem.last_accessed.replace('Z', '+00:00'))
                days_old = (datetime.now(timezone.utc) - created).days
                recency = max(0, 1 - days_old / 365)
            except Exception:
                recency = 0.5

            # Access frequency bonus
            freq = min(1.0, mem.access_count / 10)

            total = word_score * 0.5 + tag_score * 0.2 + recency * 0.2 + freq * 0.1

            if total > 0:
                scored.append((total, mem))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in scored[:limit]]

    def record_instinct(self, trigger: str, response: str, success: bool):
        """Record an instinct pattern and update its weight."""
        pattern_key = hashlib.md5(trigger.encode()).hexdigest()[:10]

        if pattern_key not in self.instincts:
            self.instincts[pattern_key] = InstinctPattern(
                pattern_id=pattern_key,
                trigger=trigger,
                response=response
            )

        self.instincts[pattern_key].update(success)
        self.save()

    def get_instinct(self, trigger: str) -> Optional[InstinctPattern]:
        """Find the best matching instinct for a trigger."""
        trigger_lower = trigger.lower()
        best_match = None
        best_score = 0

        for pattern in self.instincts.values():
            trigger_words = set(pattern.trigger.lower().split())
            query_words = set(trigger_lower.split())
            overlap = len(trigger_words & query_words) / max(len(query_words), 1)
            weighted_score = overlap * pattern.weight

            if weighted_score > best_score:
                best_score = weighted_score
                best_match = pattern

        return best_match if best_score > 0.2 else None

    def get_stats(self) -> Dict:
        """Get memory engine statistics."""
        return {
            "total_memories": len(self.memories),
            "total_instincts": len(self.instincts),
            "by_type": {t: sum(1 for m in self.memories.values() if m.memory_type == t)
                       for t in set(m.memory_type for m in self.memories.values())} if self.memories else {},
            "avg_confidence": mean([m.confidence for m in self.memories.values()]) if self.memories else 0,
            "avg_instinct_weight": mean([i.weight for i in self.instincts.values()]) if self.instincts else 0,
            "total_relations": sum(
                sum(len(v) for v in m.relations.values())
                for m in self.memories.values()
            )
        }

    def score_quality(self) -> Dict[str, float]:
        """Score the quality of the memory system (for benchmarking)."""
        stats = self.get_stats()

        return {
            "memory_quality": min(100, (
                stats["total_memories"] * 2 +
                stats["total_instincts"] * 3 +
                stats["total_relations"] * 1.5 +
                stats["avg_confidence"] * 20 +
                stats["avg_instinct_weight"] * 15
            )),
            "persistence_score": 85 if stats["total_memories"] > 0 else 0,
            "relation_diversity": min(100, len(set(
                r for m in self.memories.values() for r in m.relations.keys()
            )) / len(RELATION_TYPES) * 100) if self.memories else 0,
            "instinct_effectiveness": stats["avg_instinct_weight"] * 50 if self.instincts else 0
        }


def mean(values):
    return sum(values) / len(values) if values else 0
