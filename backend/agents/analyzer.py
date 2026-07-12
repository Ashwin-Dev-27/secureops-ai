"""
Vulnerability Analyzer Agent — uses Fireworks AI (Gemma 3) to analyze code
for security vulnerabilities and provide detailed AI-powered explanations.
"""

from __future__ import annotations
import json
import uuid
from datetime import datetime
from loguru import logger

from backend.agents.router import ModelRouter
from backend.models.schemas import (
    ScanAnalysis, Vulnerability, SeveritySummary, ChatResponse, ChatMessage
)

ANALYSIS_SYSTEM_PROMPT = """You are SecureOps AI, an expert security engineer and code auditor.
Analyze the provided code for security vulnerabilities. Be thorough but precise.

For each vulnerability found, return a JSON array with objects containing:
- title: Short name of the vulnerability
- description: Detailed explanation of what's wrong and why it's dangerous
- severity: one of "critical", "high", "medium", "low", "info"
- category: vulnerability category (e.g. "SQL Injection", "XSS", "Path Traversal", "Hardcoded Secret", "SSRF", "Command Injection")
- line_start: starting line number (integer, if detectable)
- line_end: ending line number (integer, if detectable)
- code_snippet: the vulnerable code excerpt (string)
- cve_id: related CVE if applicable (string or null)
- remediation_hint: specific, actionable fix guidance
- confidence: confidence score 0.0–1.0

Respond ONLY with a valid JSON array. No markdown, no prose, just the array.
If no vulnerabilities found, return [].
"""

CHAT_SYSTEM_PROMPT = """You are SecureOps AI, an expert DevSecOps engineer and security consultant.
Help developers understand and fix security issues in their code.
Be concise, practical, and specific. Use code examples when helpful.
If given code context, analyze it and answer questions about it.
"""


class VulnerabilityAnalyzer:
    def __init__(self, router: ModelRouter):
        self.router = router

    async def analyze(
        self,
        code: str,
        language: str,
        raw_findings: list[dict],
        context: str | None = None,
    ) -> ScanAnalysis:
        """
        Run AI-powered vulnerability analysis on the given code.
        """
        # Build the prompt
        context_section = f"\nFile context: {context}" if context else ""
        static_section = ""
        if raw_findings:
            static_section = f"\n\nStatic analyzer pre-findings:\n{json.dumps(raw_findings, indent=2)}"

        user_msg = f"""Analyze this {language} code for security vulnerabilities:{context_section}

```{language}
{code}
```{static_section}

Return a JSON array of all vulnerabilities found."""

        messages = [
            {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ]

        content, model_used, tokens_used = await self.router.complete(
            messages=messages,
            task_type="analysis",
            temperature=0.05,
            max_tokens=3000,
        )

        # Parse AI response
        vulnerabilities = self._parse_vulns(content)

        # Build severity summary
        summary = self._build_summary(vulnerabilities)

        return ScanAnalysis(
            scan_id=str(uuid.uuid4()),
            vulnerabilities=vulnerabilities,
            severity_summary=summary,
            model_used=model_used.split("/")[-1],
            tokens_used=tokens_used,
            scanned_at=datetime.utcnow(),
        )

    def _parse_vulns(self, content: str) -> list[Vulnerability]:
        """Parse AI JSON response into Vulnerability objects."""
        try:
            # Strip markdown code fences if present
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]

            data = json.loads(content.strip())

            # If the response is a dict (e.g. error wrapper), extract the vulns list
            if isinstance(data, dict):
                if "error" in data:
                    logger.warning(f"AI returned error: {data['error']}")
                data = data.get("vulnerabilities", data.get("findings", []))

            if not isinstance(data, list):
                logger.warning(f"Expected list, got {type(data).__name__}")
                return []

            vulns = []
            for item in data:
                if not isinstance(item, dict):
                    continue
                try:
                    vulns.append(Vulnerability(**item))
                except Exception as e:
                    logger.warning(f"Skipping malformed vuln: {e}")
            return vulns
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response as JSON: {e}\nContent: {content[:200]}")
            return []

    def _build_summary(self, vulns: list[Vulnerability]) -> SeveritySummary:
        """Calculate severity counts and a risk score."""
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}
        weights = {"critical": 10, "high": 7, "medium": 4, "low": 1, "info": 0}

        for v in vulns:
            counts[v.severity] += 1

        raw_score = sum(counts[s] * weights[s] for s in weights)
        risk_score = min(100.0, raw_score * 2.5)

        return SeveritySummary(
            **counts,
            total=len(vulns),
            risk_score=round(risk_score, 1),
        )

    async def chat(
        self,
        message: str,
        conversation_history: list[ChatMessage],
        code_context: str | None = None,
    ) -> ChatResponse:
        """AI Copilot chat endpoint — answer security questions."""

        system_content = CHAT_SYSTEM_PROMPT
        if code_context:
            system_content += f"\n\nCode context provided by user:\n```\n{code_context}\n```"

        messages = [{"role": "system", "content": system_content}]

        # Add conversation history
        for msg in conversation_history[-10:]:  # last 10 turns
            messages.append({"role": msg.role, "content": msg.content})

        messages.append({"role": "user", "content": message})

        content, model_used, tokens_used = await self.router.complete(
            messages=messages,
            task_type="chat",
            temperature=0.3,
            max_tokens=1024,
        )

        return ChatResponse(
            reply=content,
            model_used=model_used.split("/")[-1],
            tokens_used=tokens_used,
        )
