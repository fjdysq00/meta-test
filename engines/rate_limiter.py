"""
Meta-Test v2.0 APEX - Engine: API Rate Limit Analyzer
NOBODY ELSE HAS THIS.

Analyzes code for rate limiting implementation, detects missing rate limits,
and suggests specific rate limiting strategies.
"""

import re
from typing import Dict, List

class RateLimitEngine:
    """
    Analyze API rate limiting implementation.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze(self, code: str, framework: str = "auto") -> Dict:
        """Check for rate limiting in API code."""
        findings = []

        if framework == "auto":
            framework = self._detect_framework(code)

        # Check if rate limiting exists
        has_rate_limit = bool(re.search(
            r'rate.?limit|throttle|RateLimit|rateLimit|slowDown|express-rate-limit|'
            r'flask.limiter|django-ratelimit|ratelimit|limit_req|ngx_http_limit',
            code, re.IGNORECASE
        ))

        # Check for API endpoints
        endpoints = self._find_endpoints(code, framework)

        if endpoints and not has_rate_limit:
            findings.append({
                "type": "no_rate_limiting",
                "severity": "high",
                "description": f"{len(endpoints)} API endpoints found but NO rate limiting",
                "fix": self._get_fix_for_framework(framework),
                "endpoints_at_risk": len(endpoints)
            })

        # Check for authentication endpoints without stricter limits
        auth_endpoints = [e for e in endpoints if any(kw in e.lower() for kw in ['login', 'register', 'signup', 'auth', 'token'])]
        if auth_endpoints and has_rate_limit:
            # Check if auth endpoints have stricter limits
            if not re.search(r'login.*(?:5|10|3)\b|auth.*(?:5|10|3)\b', code):
                findings.append({
                    "type": "weak_auth_limit",
                    "severity": "high",
                    "description": f"Auth endpoints ({len(auth_endpoints)}) should have stricter rate limits (5-10/min)",
                    "fix": "Apply stricter limits to login/register endpoints to prevent brute force"
                })

        # Check for rate limit response headers
        if has_rate_limit and not re.search(r'X-RateLimit|RateLimit-Remaining|Retry-After', code):
            findings.append({
                "type": "no_rate_headers",
                "severity": "medium",
                "description": "Rate limiting exists but no response headers sent",
                "fix": "Add X-RateLimit-Limit, X-RateLimit-Remaining, Retry-After headers"
            })

        # Check for distributed rate limiting
        if has_rate_limit and re.search(r'memory|MemoryStore|Map\(\)', code):
            if re.search(r'cluster|pm2|kubernetes|docker|replica', code, re.IGNORECASE):
                findings.append({
                    "type": "memory_store_in_cluster",
                    "severity": "critical",
                    "description": "Memory-based rate limiting in clustered environment - limits don't sync across instances",
                    "fix": "Use Redis or shared store for distributed rate limiting"
                })

        # Check for missing IP extraction
        if has_rate_limit and not re.search(r'X-Forwarded-For|X-Real-IP|req\.ip|request\.ip|remote_addr', code):
            findings.append({
                "type": "no_ip_extraction",
                "severity": "medium",
                "description": "Rate limiting without proper client IP extraction",
                "fix": "Use X-Forwarded-For header behind proxy, configure trust proxy"
            })

        return {
            "framework": framework,
            "has_rate_limiting": has_rate_limit,
            "total_endpoints": len(endpoints),
            "total_findings": len(findings),
            "critical": sum(1 for f in findings if f.get("severity") == "critical"),
            "high": sum(1 for f in findings if f.get("severity") == "high"),
            "findings": findings,
            "security_score": max(0, 100 - sum(
                20 if f.get("severity") == "critical" else 10 if f.get("severity") == "high" else 5
                for f in findings
            ))
        }

    def _detect_framework(self, code: str) -> str:
        """Detect the API framework being used."""
        if 'express' in code.lower() or 'require(' in code and 'express' in code:
            return "express"
        elif 'flask' in code.lower() or '@app.route' in code:
            return "flask"
        elif 'fastapi' in code.lower() or 'APIRouter' in code:
            return "fastapi"
        elif 'django' in code.lower():
            return "django"
        elif 'koa' in code.lower():
            return "koa"
        elif 'hono' in code.lower():
            return "hono"
        return "unknown"

    def _find_endpoints(self, code: str, framework: str) -> List[str]:
        """Find all API endpoint definitions."""
        endpoints = []

        patterns = [
            r'@(?:app|router)\.(?:get|post|put|delete|patch|route)\s*\(\s*["\']([^"\']+)',
            r'app\.(?:get|post|put|delete|patch)\s*\(\s*["\']([^"\']+)',
            r'router\.(?:get|post|put|delete|patch)\s*\(\s*["\']([^"\']+)',
            r'@(?:Get|Post|Put|Delete|Patch|All)\s*\(\s*["\']([^"\']+)',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, code)
            endpoints.extend(matches)

        return list(set(endpoints))

    def _get_fix_for_framework(self, framework: str) -> str:
        """Get framework-specific rate limiting fix."""
        fixes = {
            "express": "npm install express-rate-limit\nconst rateLimit = require('express-rate-limit');\napp.use(rateLimit({ windowMs: 15*60*1000, max: 100 }));",
            "flask": "pip install flask-limiter\nfrom flask_limiter import Limiter\nlimiter = Limiter(app, default_limits=['100 per hour'])",
            "fastapi": "pip install slowapi\nfrom slowapi import Limiter\nlimiter = Limiter(key_func=get_remote_address)",
            "django": "pip install django-ratelimit\n@ratelimit(key='ip', rate='100/h')",
        }
        return fixes.get(framework, "Add rate limiting middleware for your framework")

    def suggest_limits(self, endpoint_type: str = "general") -> Dict:
        """Suggest rate limit configurations."""
        suggestions = {
            "general_api": {
                "window": "15 minutes",
                "max_requests": 100,
                "description": "Standard API endpoint"
            },
            "authentication": {
                "window": "15 minutes",
                "max_requests": 5,
                "description": "Login/register - prevent brute force"
            },
            "password_reset": {
                "window": "1 hour",
                "max_requests": 3,
                "description": "Password reset - prevent abuse"
            },
            "search": {
                "window": "1 minute",
                "max_requests": 30,
                "description": "Search endpoint - prevent scraping"
            },
            "file_upload": {
                "window": "1 hour",
                "max_requests": 20,
                "description": "File upload - prevent storage abuse"
            },
            "webhook": {
                "window": "1 minute",
                "max_requests": 1000,
                "description": "Webhook receiver - high throughput needed"
            },
            "public_api": {
                "window": "1 hour",
                "max_requests": 1000,
                "description": "Public API with API key"
            }
        }

        return suggestions.get(endpoint_type, suggestions["general_api"])
