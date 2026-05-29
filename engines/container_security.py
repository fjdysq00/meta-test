"""
Meta-Test v2.0 APEX - Engine: Docker & Container Security Checker
NOBODY ELSE HAS THIS.

Checks Dockerfiles and docker-compose files for security issues,
performance problems, and best practices.
"""

import re
from typing import Dict, List

class ContainerSecurityEngine:
    """
    Check Docker and container configurations for security and best practices.
    This feature DOES NOT EXIST in any other Claude Code skill.
    """

    def analyze_dockerfile(self, content: str) -> Dict:
        """Analyze a Dockerfile for security and best practice issues."""
        findings = []

        findings.extend(self._check_root_user(content))
        findings.extend(self._check_base_image(content))
        findings.extend(self._check_secrets(content))
        findings.extend(self._check_health_check(content))
        findings.extend(self._check_layer_optimization(content))
        findings.extend(self._check_specific_versions(content))
        findings.extend(self._check_add_vs_copy(content))
        findings.extend(self._check_expose(content))

        critical = sum(1 for f in findings if f["severity"] == "critical")
        high = sum(1 for f in findings if f["severity"] == "high")

        return {
            "total_findings": len(findings),
            "critical": critical,
            "high": high,
            "security_score": max(0, 100 - critical * 20 - high * 10),
            "findings": findings
        }

    def analyze_compose(self, content: str) -> Dict:
        """Analyze docker-compose.yml for security issues."""
        findings = []

        # Privileged mode
        if 'privileged: true' in content:
            findings.append({
                "type": "privileged",
                "severity": "critical",
                "description": "Container runs in privileged mode - full host access",
                "suggestion": "Remove privileged: true, use specific capabilities instead"
            })

        # Host network
        if 'network_mode: host' in content:
            findings.append({
                "type": "host_network",
                "severity": "high",
                "description": "Container uses host network - shares host network stack",
                "suggestion": "Use bridge network with explicit port mappings"
            })

        # Mounting docker socket
        if '/var/run/docker.sock' in content:
            findings.append({
                "type": "docker_sock",
                "severity": "critical",
                "description": "Docker socket mounted - container can control Docker daemon",
                "suggestion": "Remove docker.sock mount unless absolutely necessary"
            })

        # No resource limits
        if 'mem_limit' not in content and 'cpus:' not in content and 'deploy:' not in content:
            findings.append({
                "type": "no_limits",
                "severity": "high",
                "description": "No resource limits (memory/CPU) - can cause host OOM",
                "suggestion": "Add mem_limit and cpus to prevent resource exhaustion"
            })

        # Environment variables with secrets
        env_patterns = re.findall(r'(?:PASSWORD|SECRET|API_KEY|TOKEN|PRIVATE_KEY)\s*[:=]', content, re.IGNORECASE)
        if env_patterns:
            findings.append({
                "type": "secrets_in_env",
                "severity": "critical",
                "description": f"{len(env_patterns)} secrets in environment variables",
                "suggestion": "Use Docker secrets or external secret management"
            })

        return {
            "total_findings": len(findings),
            "critical": sum(1 for f in findings if f["severity"] == "critical"),
            "high": sum(1 for f in findings if f["severity"] == "high"),
            "findings": findings
        }

    def _check_root_user(self, content: str) -> List[Dict]:
        findings = []
        has_user = bool(re.search(r'^USER\s+(?!root)', content, re.MULTILINE))
        has_root_user = bool(re.search(r'^USER\s+root', content, re.MULTILINE))

        if not has_user or has_root_user:
            findings.append({
                "type": "root_user",
                "severity": "critical",
                "description": "Container runs as root user",
                "suggestion": "Add 'USER nonroot' after installing dependencies"
            })
        return findings

    def _check_base_image(self, content: str) -> List[Dict]:
        findings = []
        from_match = re.search(r'^FROM\s+(\S+)', content, re.MULTILINE)
        if from_match:
            image = from_match.group(1)
            # Check for :latest or no tag
            if ':' not in image or image.endswith(':latest'):
                findings.append({
                    "type": "mutable_tag",
                    "severity": "high",
                    "description": f"Base image '{image}' uses mutable tag (:latest or no tag)",
                    "suggestion": "Pin to specific version hash: FROM image:sha256@abc123..."
                })
            # Check for non-minimal base
            if 'ubuntu' in image.lower() or 'debian' in image.lower():
                if 'slim' not in image and 'alpine' not in image:
                    findings.append({
                        "type": "large_image",
                        "severity": "medium",
                        "description": f"Large base image '{image}' - consider alpine or slim variant",
                        "suggestion": "Use alpine or slim variant to reduce image size and attack surface"
                    })
        return findings

    def _check_secrets(self, content: str) -> List[Dict]:
        findings = []

        # ENV with secrets
        env_secrets = re.findall(r'^ENV\s+.*?(?:PASSWORD|SECRET|KEY|TOKEN|CREDENTIAL)\s*=', content, re.MULTILINE | re.IGNORECASE)
        if env_secrets:
            findings.append({
                "type": "env_secret",
                "severity": "critical",
                "description": f"{len(env_secrets)} secret(s) hardcoded in ENV instructions",
                "suggestion": "Use build secrets (RUN --mount=type=secret) or runtime environment variables"
            })

        # COPY with potential secrets
        if re.search(r'COPY.*(?:\.env|\.secret|\.key|\.pem|id_rsa)', content):
            findings.append({
                "type": "secret_file",
                "severity": "critical",
                "description": "Secret/key file copied into image",
                "suggestion": "Use .dockerignore and never copy secrets into images"
            })

        # Hardcoded URLs with credentials
        if re.search(r'https?://\w+:\w+@', content):
            findings.append({
                "type": "cred_in_url",
                "severity": "critical",
                "description": "URL with embedded credentials in Dockerfile",
                "suggestion": "Use build args or secrets for credentials"
            })

        return findings

    def _check_health_check(self, content: str) -> List[Dict]:
        findings = []
        if not re.search(r'^HEALTHCHECK', content, re.MULTILINE):
            findings.append({
                "type": "no_healthcheck",
                "severity": "medium",
                "description": "No HEALTHCHECK instruction",
                "suggestion": "Add HEALTHCHECK for container orchestration (K8s, ECS, Docker Swarm)"
            })
        return findings

    def _check_layer_optimization(self, content: str) -> List[Dict]:
        findings = []

        # Multiple RUN statements that could be combined
        run_count = len(re.findall(r'^RUN\s+', content, re.MULTILINE))
        if run_count > 5:
            findings.append({
                "type": "too_many_layers",
                "severity": "medium",
                "description": f"{run_count} RUN instructions - creates bloated image layers",
                "suggestion": "Combine related RUN commands with && to reduce layers"
            })

        # apt-get update without install in same layer
        if re.search(r'apt-get\s+update', content) and re.search(r'apt-get\s+install', content):
            update_line = content.index('apt-get update') if 'apt-get update' in content else -1
            install_line = content.index('apt-get install') if 'apt-get install' in content else -1
            if update_line >= 0 and install_line >= 0 and abs(update_line - install_line) > 200:
                findings.append({
                    "type": "cache_bust",
                    "severity": "high",
                    "description": "apt-get update and install in different layers",
                    "suggestion": "Combine: RUN apt-get update && apt-get install -y pkg && rm -rf /var/lib/apt/lists/*"
                })

        # Missing cleanup
        if re.search(r'apt-get\s+install', content) and not re.search(r'rm\s+-rf\s+/var/lib/apt/lists', content):
            findings.append({
                "type": "no_cleanup",
                "severity": "medium",
                "description": "apt-get install without cleaning cache",
                "suggestion": "Add '&& rm -rf /var/lib/apt/lists/*' to reduce image size"
            })

        return findings

    def _check_specific_versions(self, content: str) -> List[Dict]:
        findings = []

        # pip install without version pin
        unpinned_pip = re.findall(r'pip\s+install\s+(?!-[r-])(\w+)(?!\s*=\s*=)', content)
        if unpinned_pip:
            findings.append({
                "type": "unpinned_deps",
                "severity": "medium",
                "description": f"{len(unpinned_pip)} pip packages without version pins",
                "suggestion": "Pin all package versions: pip install pkg==1.2.3"
            })

        return findings

    def _check_add_vs_copy(self, content: str) -> List[Dict]:
        findings = []

        # ADD used for local files (should use COPY)
        add_matches = re.findall(r'^ADD\s+(?!https?://)', content, re.MULTILINE)
        if add_matches:
            findings.append({
                "type": "add_for_files",
                "severity": "medium",
                "description": f"ADD used {len(add_matches)} time(s) for local files",
                "suggestion": "Use COPY for local files. ADD only for tar extraction or URLs"
            })

        return findings

    def _check_expose(self, content: str) -> List[Dict]:
        findings = []

        # Exposed privileged ports
        ports = re.findall(r'EXPOSE\s+(\d+)', content)
        for port in ports:
            if int(port) < 1024 and port != '80' and port != '443':
                findings.append({
                    "type": "privileged_port",
                    "severity": "medium",
                    "description": f"Privileged port {port} exposed",
                    "suggestion": "Use ports > 1024 to avoid requiring root"
                })

        return findings
