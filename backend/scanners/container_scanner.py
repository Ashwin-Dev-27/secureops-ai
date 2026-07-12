"""
Container Scanner — wraps Trivy for container image, filesystem, and
Dockerfile scanning. Provides structured vulnerability results that
feed into the AI analyzer for enrichment.
"""

from __future__ import annotations
import asyncio
import json
import shutil
from loguru import logger
from dataclasses import dataclass, field


@dataclass
class TrivyVuln:
    id: str
    severity: str
    title: str
    pkg_name: str
    installed_version: str
    fixed_version: str
    target: str


@dataclass
class TrivyResult:
    scan_type: str
    target: str
    total_vulns: int = 0
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    unknown: int = 0
    vulns: list[TrivyVuln] = field(default_factory=list)
    error: str | None = None


class ContainerScanner:
    """
    Async wrapper around Trivy for container security scanning.

    Supports:
      - Image scanning: `trivy image <image_name>`
      - Filesystem scanning: `trivy fs <path>`
      - Dockerfile scanning: `trivy config <path>`
    """

    SEVERITY_MAP = {
        "CRITICAL": "critical",
        "HIGH": "high",
        "MEDIUM": "medium",
        "LOW": "low",
        "UNKNOWN": "info",
    }

    def __init__(self):
        self.trivy_path = shutil.which("trivy") or "trivy"
        logger.info(f"ContainerScanner initialized | trivy={self.trivy_path}")

    async def _run_trivy(self, args: list[str], timeout: int = 120) -> tuple[str, str, int]:
        """Run a trivy command and return (stdout, stderr, returncode)."""
        cmd = [self.trivy_path] + args
        logger.debug(f"Running: {' '.join(cmd)}")

        try:
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
            return (
                stdout.decode("utf-8", errors="replace"),
                stderr.decode("utf-8", errors="replace"),
                proc.returncode or 0,
            )
        except asyncio.TimeoutError:
            logger.error(f"Trivy command timed out after {timeout}s")
            proc.kill()
            return "", "Trivy timed out", 1
        except FileNotFoundError:
            logger.error("Trivy binary not found")
            return "", "Trivy not installed. Install from https://github.com/aquasecurity/trivy", 1

    def _parse_json_output(self, stdout: str) -> list[dict]:
        """Parse Trivy JSON output into a list of result dicts."""
        try:
            data = json.loads(stdout)
            if isinstance(data, dict):
                return [data]
            return data
        except json.JSONDecodeError:
            logger.warning("Failed to parse Trivy JSON output")
            return []

    def _extract_vulns(self, result: dict) -> TrivyResult:
        """Extract vulnerability information from a single Trivy result."""
        target = result.get("Target", "unknown")
        scan_type = "image"

        if "Results" in result:
            # This is a top-level result with nested Results
            results = result["Results"]
            all_vulns = []
            counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}

            for r in results:
                for v in r.get("Vulnerabilities", []):
                    severity = self.SEVERITY_MAP.get(v.get("Severity", "").upper(), "info")
                    counts[severity] += 1
                    all_vulns.append(TrivyVuln(
                        id=v.get("VulnerabilityID", ""),
                        severity=severity,
                        title=v.get("Title", ""),
                        pkg_name=v.get("PkgName", ""),
                        installed_version=v.get("InstalledVersion", ""),
                        fixed_version=v.get("FixedVersion", ""),
                        target=r.get("Target", target),
                    ))

            return TrivyResult(
                scan_type=scan_type,
                target=target,
                total_vulns=len(all_vulns),
                critical=counts["critical"],
                high=counts["high"],
                medium=counts["medium"],
                low=counts["low"],
                unknown=counts["info"],
                vulns=all_vulns,
            )

        # Flat result
        vulns = []
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}

        for v in result.get("Vulnerabilities", []):
            severity = self.SEVERITY_MAP.get(v.get("Severity", "").upper(), "info")
            counts[severity] += 1
            vulns.append(TrivyVuln(
                id=v.get("VulnerabilityID", ""),
                severity=severity,
                title=v.get("Title", ""),
                pkg_name=v.get("PkgName", ""),
                installed_version=v.get("InstalledVersion", ""),
                fixed_version=v.get("FixedVersion", ""),
                target=target,
            ))

        return TrivyResult(
            scan_type=scan_type,
            target=target,
            total_vulns=len(vulns),
            critical=counts["critical"],
            high=counts["high"],
            medium=counts["medium"],
            low=counts["low"],
            unknown=counts["info"],
            vulns=vulns,
        )

    async def scan_image(self, image_name: str) -> TrivyResult:
        """Scan a container image for known CVEs."""
        logger.info(f"Scanning image: {image_name}")

        stdout, stderr, rc = await self._run_trivy([
            "image",
            "--format", "json",
            "--severity", "CRITICAL,HIGH,MEDIUM,LOW",
            image_name,
        ])

        if rc != 0 and not stdout:
            return TrivyResult(
                scan_type="image",
                target=image_name,
                error=f"Trivy failed (rc={rc}): {stderr[:500]}",
            )

        results = self._parse_json_output(stdout)
        if not results:
            return TrivyResult(
                scan_type="image",
                target=image_name,
                error="No results returned from Trivy",
            )

        combined = self._extract_vulns({"Results": results})
        combined.scan_type = "image"
        combined.target = image_name

        logger.info(f"Image scan complete: {combined.total_vulns} vulns "
                     f"(C={combined.critical} H={combined.high} M={combined.medium} L={combined.low})")
        return combined

    async def scan_filesystem(self, path: str) -> TrivyResult:
        """Scan a filesystem directory for vulnerabilities and misconfigs."""
        logger.info(f"Scanning filesystem: {path}")

        stdout, stderr, rc = await self._run_trivy([
            "fs",
            "--format", "json",
            "--severity", "CRITICAL,HIGH,MEDIUM,LOW",
            "--scanners", "vuln,misconfig,secret",
            path,
        ])

        if rc != 0 and not stdout:
            return TrivyResult(
                scan_type="filesystem",
                target=path,
                error=f"Trivy failed (rc={rc}): {stderr[:500]}",
            )

        results = self._parse_json_output(stdout)
        if not results:
            return TrivyResult(
                scan_type="filesystem",
                target=path,
                error="No results returned from Trivy",
            )

        combined = self._extract_vulns({"Results": results})
        combined.scan_type = "filesystem"
        combined.target = path

        logger.info(f"Filesystem scan complete: {combined.total_vulns} vulns")
        return combined

    async def scan_dockerfile(self, path: str) -> TrivyResult:
        """Scan a Dockerfile for misconfigurations."""
        logger.info(f"Scanning Dockerfile: {path}")

        stdout, stderr, rc = await self._run_trivy([
            "config",
            "--format", "json",
            "--severity", "CRITICAL,HIGH,MEDIUM,LOW",
            path,
        ])

        if rc != 0 and not stdout:
            return TrivyResult(
                scan_type="dockerfile",
                target=path,
                error=f"Trivy failed (rc={rc}): {stderr[:500]}",
            )

        results = self._parse_json_output(stdout)
        if not results:
            return TrivyResult(
                scan_type="dockerfile",
                target=path,
                error="No results returned from Trivy",
            )

        combined = self._extract_vulns({"Results": results})
        combined.scan_type = "dockerfile"
        combined.target = path

        logger.info(f"Dockerfile scan complete: {combined.total_vulns} issues")
        return combined

    def to_dict(self, result: TrivyResult) -> dict:
        """Convert TrivyResult to a JSON-serializable dict."""
        return {
            "scan_type": result.scan_type,
            "target": result.target,
            "total_vulns": result.total_vulns,
            "critical": result.critical,
            "high": result.high,
            "medium": result.medium,
            "low": result.low,
            "unknown": result.unknown,
            "error": result.error,
            "vulnerabilities": [
                {
                    "id": v.id,
                    "severity": v.severity,
                    "title": v.title,
                    "pkg_name": v.pkg_name,
                    "installed_version": v.installed_version,
                    "fixed_version": v.fixed_version,
                    "target": v.target,
                }
                for v in result.vulns
            ],
        }
