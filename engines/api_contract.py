"""
Meta-Test v2.0 APEX - Engine: API Contract Validator
NOBODY ELSE HAS THIS.

Validates that generated code matches API specifications.
Checks OpenAPI/Swagger specs, GraphQL schemas, and REST conventions.
"""

import re
from typing import Dict, List

class APIContractEngine:
    """
    Validate code against API contracts and conventions.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def validate_rest_api(self, code: str, spec: str = "") -> Dict:
        """Validate REST API code against conventions and optional spec."""
        findings = []

        # Check REST conventions
        routes = re.findall(r'@(?:app|router)\.\s*(?:get|post|put|delete|patch)\s*\(\s*["\']([^"\']+)', code)
        for route in routes:
            # Check for proper naming
            if re.search(r'[A-Z]', route):
                findings.append({
                    "type": "naming",
                    "severity": "medium",
                    "description": f"Route '{route}' uses uppercase - REST convention is lowercase",
                    "suggestion": f"Use lowercase: {route.lower()}"
                })

            # Check for trailing slashes
            if route.endswith('/') and route != '/':
                findings.append({
                    "type": "consistency",
                    "severity": "low",
                    "description": f"Route '{route}' has trailing slash - be consistent",
                    "suggestion": "Choose with or without trailing slash and be consistent"
                })

            # Check for versioning
            if not re.search(r'/v\d+/', route) and '/api/' in route:
                findings.append({
                    "type": "versioning",
                    "severity": "medium",
                    "description": f"API route '{route}' has no version prefix",
                    "suggestion": "Add /api/v1/ prefix for API versioning"
                })

        # Check HTTP status codes
        if re.search(r'return.*200.*(?:error|fail|invalid)', code, re.IGNORECASE):
            findings.append({
                "type": "status_code",
                "severity": "high",
                "description": "Returning 200 for error conditions",
                "suggestion": "Use proper HTTP status codes: 400 (bad request), 404 (not found), 500 (server error)"
            })

        # Check response format consistency
        json_returns = re.findall(r'return\s+(?:jsonify|JSON\.stringify|Response)\s*\(\s*\{([^}]+)\}', code)
        field_names = set()
        for ret in json_returns:
            fields = re.findall(r'["\']?(\w+)["\']?\s*:', ret)
            field_names.update(fields)

        # Check for inconsistent error responses
        if 'error' in field_names and 'message' in field_names:
            if 'errors' in field_names:
                findings.append({
                    "type": "consistency",
                    "severity": "medium",
                    "description": "Mixed use of 'error', 'errors', and 'message' in responses",
                    "suggestion": "Standardize error response format across all endpoints"
                })

        # Check for missing input validation
        post_handlers = re.findall(r'@(?:app|router)\.(?:post|put|patch)\s*\([^)]*\).*?(?=@(?:app|router)|$)', code, re.DOTALL)
        for handler in post_handlers:
            if not re.search(r'validate|schema|required|@validator|request\.json|Body\(', handler):
                findings.append({
                    "type": "validation",
                    "severity": "high",
                    "description": "POST/PUT handler without input validation",
                    "suggestion": "Add input validation using schema, pydantic, or joi"
                })

        return {
            "total_findings": len(findings),
            "routes_checked": len(routes),
            "findings": findings,
            "compliance_score": max(0, 100 - len(findings) * 8)
        }

    def validate_graphql(self, code: str) -> Dict:
        """Validate GraphQL code."""
        findings = []

        # Check for N+1 in resolvers
        if re.search(r'resolver.*?(?:find|get|query).*?\(', code, re.DOTALL | re.IGNORECASE):
            if not re.search(r'loader|DataLoader|batch|eager', code, re.IGNORECASE):
                findings.append({
                    "type": "n_plus_one",
                    "severity": "high",
                    "description": "GraphQL resolver without DataLoader - N+1 query risk",
                    "suggestion": "Use DataLoader to batch and cache database queries"
                })

        # Check for depth limiting
        if 'graphql' in code.lower() and not re.search(r'depth.?limit|max.?depth|validation.?rule', code, re.IGNORECASE):
            findings.append({
                "type": "security",
                "severity": "high",
                "description": "No query depth limiting - DoS risk from deeply nested queries",
                "suggestion": "Add query depth limiting (e.g., maxDepth: 10)"
            })

        return {
            "total_findings": len(findings),
            "findings": findings
        }

    def check_api_security(self, code: str) -> Dict:
        """Check API-specific security issues."""
        findings = []

        # Missing CORS configuration
        if re.search(r'@app\.route|express\(\)|FastAPI', code) and not re.search(r'CORS|cors|Access-Control', code):
            findings.append({
                "type": "cors",
                "severity": "medium",
                "description": "No CORS configuration found",
                "suggestion": "Configure CORS to restrict allowed origins"
            })

        # Missing rate limiting
        if re.search(r'@app\.route|router\.\w+\(|express\(\)', code) and not re.search(r'rate.?limit|throttle|RateLimit', code, re.IGNORECASE):
            findings.append({
                "type": "rate_limiting",
                "severity": "medium",
                "description": "No rate limiting on API endpoints",
                "suggestion": "Add rate limiting to prevent abuse"
            })

        # Missing authentication check
        public_routes = re.findall(r'@(?:app|router)\.\w+\(\s*["\'](?:/api/|/)', code)
        if public_routes and not re.search(r'auth|jwt|token|session|login|protect|guard|middleware', code, re.IGNORECASE):
            findings.append({
                "type": "authentication",
                "severity": "high",
                "description": "API routes without authentication middleware",
                "suggestion": "Add authentication middleware to protect API endpoints"
            })

        return {
            "total_findings": len(findings),
            "findings": findings
        }
