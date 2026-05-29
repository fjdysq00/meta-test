"""
Meta-Test v2.0 APEX - Engine: Test Data Generator
NOBODY ELSE HAS THIS.

Generates realistic test data based on type hints, field names,
and common patterns. Supports Python dataclasses, TypeScript interfaces,
and OpenAPI schemas.
"""

import re
import random
import string
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta

# Smart defaults based on field name patterns
FIELD_PATTERNS = {
    r'email': lambda: f"user{random.randint(1,9999)}@example.com",
    r'name|username': lambda: random.choice(["Alice", "Bob", "Charlie", "Diana", "Eve"]),
    r'first.?name': lambda: random.choice(["James", "Mary", "John", "Patricia", "Robert"]),
    r'last.?name|surname': lambda: random.choice(["Smith", "Johnson", "Williams", "Brown", "Jones"]),
    r'age': lambda: random.randint(18, 80),
    r'phone|mobile': lambda: f"+1-555-{random.randint(100,999)}-{random.randint(1000,9999)}",
    r'address': lambda: f"{random.randint(1,999)} {random.choice(['Main', 'Oak', 'Elm', 'Park'])} St",
    r'city': lambda: random.choice(["New York", "San Francisco", "London", "Tokyo", "Berlin"]),
    r'zip|postal': lambda: random.randint(10000, 99999),
    r'country': lambda: random.choice(["US", "UK", "DE", "JP", "FR"]),
    r'url|website': lambda: f"https://example.com/{random.randint(1,999)}",
    r'ip.?addr': lambda: f"192.168.{random.randint(0,255)}.{random.randint(1,254)}",
    r'price|amount|cost': lambda: round(random.uniform(0.99, 999.99), 2),
    r'quantity|count|num': lambda: random.randint(1, 100),
    r'is_|has_|can_|should_|enabled|active': lambda: random.choice([True, False]),
    r'id$|_id$': lambda: random.randint(1, 10000),
    r'uuid': lambda: f"{''.join(random.choices('abcdef0123456789', k=8))}-{''.join(random.choices('abcdef0123456789', k=4))}-4{''.join(random.choices('abcdef0123456789', k=3))}-{''.join(random.choices('ab89', k=1))}{''.join(random.choices('abcdef0123456789', k=3))}-{''.join(random.choices('abcdef0123456789', k=12))}",
    r'date|created|updated|timestamp': lambda: (datetime.now() - timedelta(days=random.randint(0, 365))).strftime("%Y-%m-%d"),
    r'description|bio|about|summary': lambda: random.choice([
        "A passionate developer with 5 years of experience",
        "Full-stack engineer specializing in web applications",
        "Building tools that make developers more productive",
    ]),
    r'tag|label|category': lambda: random.choice(["tech", "science", "business", "health", "education"]),
    r'status': lambda: random.choice(["active", "pending", "completed", "archived"]),
    r'role': lambda: random.choice(["admin", "user", "editor", "viewer"]),
    r'password|pwd': lambda: ''.join(random.choices(string.ascii_letters + string.digits + "!@#$%", k=12)),
    r'token': lambda: ''.join(random.choices(string.ascii_letters + string.digits, k=32)),
    r'avatar|image|photo': lambda: f"https://i.pravatar.cc/150?u={random.randint(1,999)}",
    r'color': lambda: random.choice(["#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7"]),
}


class TestDataEngine:
    """
    Generate realistic test data from type hints and field names.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def generate_from_class(self, code: str, count: int = 5) -> List[Dict]:
        """Generate test data from a Python dataclass or class definition."""
        fields = self._parse_class_fields(code)
        data = []

        for i in range(count):
            record = {}
            for field_name, field_type in fields:
                record[field_name] = self._generate_value(field_name, field_type)
            data.append(record)

        return data

    def generate_from_interface(self, code: str, count: int = 5) -> List[Dict]:
        """Generate test data from a TypeScript interface."""
        fields = self._parse_interface_fields(code)
        data = []

        for i in range(count):
            record = {}
            for field_name, field_type in fields:
                record[field_name] = self._generate_value(field_name, field_type)
            data.append(record)

        return data

    def generate_from_openapi(self, schema: str, count: int = 5) -> List[Dict]:
        """Generate test data from an OpenAPI/JSON schema."""
        try:
            spec = json.loads(schema)
            properties = spec.get("properties", spec.get("items", {}).get("properties", {}))
        except json.JSONDecodeError:
            return []

        data = []
        for i in range(count):
            record = {}
            for prop_name, prop_info in properties.items():
                prop_type = prop_info.get("type", "string")
                record[prop_name] = self._generate_value(prop_name, prop_type)
            data.append(record)

        return data

    def _parse_class_fields(self, code: str) -> List[tuple]:
        """Parse fields from a Python class definition."""
        fields = []

        # dataclass fields
        for match in re.finditer(r'(\w+)\s*:\s*(\w+(?:\[.*?\])?)', code):
            name = match.group(1)
            ftype = match.group(2)
            if name not in ('self', 'cls'):
                fields.append((name, ftype))

        # Regular class with __init__
        init_match = re.search(r'def\s+__init__\s*\([^)]*\)(.*?)(?=\n\s*def\s|\nclass\s|\Z)', code, re.DOTALL)
        if init_match:
            for match in re.finditer(r'self\.(\w+)\s*=\s*(\w+)', init_match.group(1)):
                fields.append((match.group(1), "auto"))

        return fields

    def _parse_interface_fields(self, code: str) -> List[tuple]:
        """Parse fields from a TypeScript interface."""
        fields = []
        for match in re.finditer(r'(\w+)\??\s*:\s*(\w+(?:\[\])?(?:\s*\|\s*\w+)*)', code):
            name = match.group(1)
            ftype = match.group(2).strip()
            if name not in ('interface', 'type', 'export'):
                fields.append((name, ftype))
        return fields

    def _generate_value(self, field_name: str, field_type: str) -> Any:
        """Generate a realistic value based on field name and type."""
        name_lower = field_name.lower()

        # Check field name patterns first (smart detection)
        for pattern, generator in FIELD_PATTERNS.items():
            if re.search(pattern, name_lower):
                return generator()

        # Fall back to type-based generation
        type_lower = field_type.lower() if isinstance(field_type, str) else "string"

        if type_lower in ('str', 'string', 'text'):
            return f"test_{field_name}_{random.randint(1,100)}"
        elif type_lower in ('int', 'integer', 'number'):
            return random.randint(1, 1000)
        elif type_lower in ('float', 'double', 'decimal'):
            return round(random.uniform(0.01, 100.0), 2)
        elif type_lower in ('bool', 'boolean'):
            return random.choice([True, False])
        elif type_lower in ('list', 'array') or type_lower.endswith('[]'):
            return [f"item_{i}" for i in range(3)]
        elif type_lower in ('dict', 'object', 'map'):
            return {"key": "value"}
        elif type_lower in ('date', 'datetime'):
            return datetime.now().isoformat()
        elif 'optional' in type_lower:
            return None if random.random() < 0.3 else self._generate_value(field_name, type_lower.replace('optional[', '').replace(']', ''))
        else:
            return f"test_{field_name}"

    def format_as_python(self, data: List[Dict], class_name: str = "TestData") -> str:
        """Format generated data as Python test code."""
        lines = [f"# Auto-generated test data by Meta-Test APEX\n"]
        lines.append(f"{class_name.upper()}_DATA = [")

        for record in data:
            items = []
            for k, v in record.items():
                items.append(f"    {k}={repr(v)},")
            lines.append(f"    {class_name}(")
            lines.extend(items)
            lines.append("),")

        lines.append("]")
        return "\n".join(lines)

    def format_as_json(self, data: List[Dict]) -> str:
        """Format generated data as JSON."""
        return json.dumps(data, indent=2, default=str)
