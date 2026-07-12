"""
Code Scanner — lightweight static analysis using pattern matching.
Acts as a pre-filter before the AI agent, improving accuracy and reducing token usage.
"""

from __future__ import annotations
import re
from loguru import logger

# Pattern library — (pattern, category, severity, hint)
PATTERNS: dict[str, list[tuple[re.Pattern, str, str, str]]] = {
    "python": [
        (re.compile(r'f["\'].*\{.*\}.*["\'].*execute|execute.*f["\'].*\{.*\}', re.I),
         "SQL Injection", "critical", "Use parameterized queries instead of f-strings in SQL"),
        (re.compile(r'subprocess\.(call|run|Popen).*shell\s*=\s*True', re.I),
         "Command Injection", "critical", "Avoid shell=True; use list form for subprocess calls"),
        (re.compile(r'eval\s*\(', re.I),
         "Code Injection", "critical", "Never use eval() on untrusted input"),
        (re.compile(r'pickle\.load|pickle\.loads', re.I),
         "Insecure Deserialization", "high", "Avoid pickle with untrusted data; use JSON"),
        (re.compile(r'password\s*=\s*["\'][^"\']+["\']', re.I),
         "Hardcoded Secret", "high", "Move credentials to environment variables"),
        (re.compile(r'secret_key\s*=\s*["\'][^"\']+["\']', re.I),
         "Hardcoded Secret", "high", "Move secret keys to environment variables"),
        (re.compile(r'requests\.get\(.*input|requests\.post\(.*input', re.I),
         "SSRF", "high", "Validate and allowlist URLs before making HTTP requests"),
        (re.compile(r'open\s*\(.*\+.*\)', re.I),
         "Path Traversal", "high", "Sanitize file paths to prevent directory traversal"),
        (re.compile(r'md5\s*\(|hashlib\.md5', re.I),
         "Weak Cryptography", "medium", "Use SHA-256 or bcrypt instead of MD5"),
        (re.compile(r'random\.random\(\)|random\.randint', re.I),
         "Insecure Randomness", "medium", "Use secrets module for security-sensitive randomness"),
        (re.compile(r'DEBUG\s*=\s*True', re.I),
         "Debug Mode Enabled", "medium", "Disable DEBUG in production"),
        (re.compile(r'verify\s*=\s*False', re.I),
         "SSL Verification Disabled", "medium", "Never disable SSL certificate verification"),
    ],
    "javascript": [
        (re.compile(r'innerHTML\s*=.*\+|innerHTML\s*\+=', re.I),
         "XSS", "critical", "Use textContent or DOMPurify to safely set HTML content"),
        (re.compile(r'eval\s*\(', re.I),
         "Code Injection", "critical", "Avoid eval() — use JSON.parse() for data"),
        (re.compile(r'document\.write\(', re.I),
         "XSS", "high", "Avoid document.write(); use DOM methods instead"),
        (re.compile(r'localStorage\.setItem.*password|sessionStorage.*password', re.I),
         "Sensitive Data Exposure", "high", "Never store passwords in localStorage/sessionStorage"),
        (re.compile(r'Math\.random\(\)', re.I),
         "Insecure Randomness", "medium", "Use crypto.getRandomValues() for security purposes"),
    ],
    "sql": [
        (re.compile(r"'\s*\+\s*\w+\s*\+\s*'|'\s*\|\|\s*\w+", re.I),
         "SQL Injection", "critical", "Use parameterized queries / prepared statements"),
        (re.compile(r'GRANT ALL|GRANT.*TO.*PUBLIC', re.I),
         "Excessive Privileges", "high", "Apply principle of least privilege for DB grants"),
    ],
}

# Fallback patterns for any language
UNIVERSAL_PATTERNS: list[tuple[re.Pattern, str, str, str]] = [
    (re.compile(r'TODO.*security|FIXME.*security|HACK.*auth', re.I),
     "Security TODO", "info", "Address security-related TODOs before deployment"),
    (re.compile(r'http://(?!localhost)', re.I),
     "Insecure HTTP", "low", "Use HTTPS for all external communications"),
]


class CodeScanner:
    """
    Fast pattern-based pre-scanner.
    Results are passed to the AI analyzer to enrich its analysis.
    """

    async def scan(self, code: str, language: str) -> list[dict]:
        """
        Scan code with regex patterns for the given language.
        Returns a list of raw finding dicts.
        """
        findings = []
        lines = code.splitlines()

        lang_patterns = PATTERNS.get(language.lower(), [])
        all_patterns = lang_patterns + UNIVERSAL_PATTERNS

        for pattern, category, severity, hint in all_patterns:
            for i, line in enumerate(lines, 1):
                if pattern.search(line):
                    findings.append({
                        "line": i,
                        "category": category,
                        "severity": severity,
                        "hint": hint,
                        "matched_line": line.strip()[:120],
                    })

        logger.info(f"Static scan found {len(findings)} pattern matches in {language} code")
        return findings
