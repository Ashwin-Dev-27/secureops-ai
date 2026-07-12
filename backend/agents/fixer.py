"""
Fix Generator Agent — uses Llama 3.3 70B via Fireworks AI to produce
secure, production-ready code fixes for detected vulnerabilities.
"""

from __future__ import annotations
import difflib
from loguru import logger

from backend.agents.router import ModelRouter
from backend.models.schemas import FixResponse

FIX_SYSTEM_PROMPT = """You are SecureOps AI, a senior security engineer.
Your job is to fix vulnerable code and return a response in this EXACT JSON format:

{
  "fixed_code": "<the complete fixed code, preserving original structure>",
  "explanation": "<clear explanation of what was vulnerable and how you fixed it>"
}

Rules:
- Preserve the original code structure and style
- Apply the minimal change needed to fix the vulnerability
- Add inline comments explaining security changes
- Never introduce new vulnerabilities
- Return ONLY the JSON object, no markdown
"""


class FixGenerator:
    def __init__(self, router: ModelRouter):
        self.router = router

    async def generate_fix(
        self,
        code: str,
        vulnerability: str,
        language: str,
        severity: str,
    ) -> FixResponse:
        """
        Generate a secure code fix for the given vulnerability.
        Always uses the most capable model (Llama 3.3 70B) for code generation.
        """
        user_msg = f"""Fix this {severity} severity {language} vulnerability:

Vulnerability: {vulnerability}

Vulnerable code:
```{language}
{code}
```

Return the fixed code as JSON with keys "fixed_code" and "explanation"."""

        messages = [
            {"role": "system", "content": FIX_SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ]

        content, model_used, tokens_used = await self.router.complete(
            messages=messages,
            task_type="fix",   # always routes to Llama 3.3 70B
            temperature=0.05,
            max_tokens=2048,
        )

        fixed_code, explanation = self._parse_fix(content, code)
        diff = self._generate_diff(code, fixed_code, language)

        logger.success(f"Fix generated | model={model_used.split('/')[-1]} tokens={tokens_used}")

        return FixResponse(
            vuln_id="",       # filled by caller
            original_code=code,
            fixed_code=fixed_code,
            explanation=explanation,
            diff=diff,
            model_used=model_used.split("/")[-1],
            tokens_used=tokens_used,
        )

    def _parse_fix(self, content: str, fallback_code: str) -> tuple[str, str]:
        """Parse the AI JSON response."""
        import json
        try:
            # Strip markdown if present
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]

            data = json.loads(content.strip())
            return data.get("fixed_code", fallback_code), data.get("explanation", "Fix applied.")
        except Exception as e:
            logger.error(f"Fix parse error: {e}")
            return fallback_code, "Could not parse fix. Please review manually."

    def _generate_diff(self, original: str, fixed: str, language: str) -> str:
        """Generate a unified diff between original and fixed code."""
        orig_lines = original.splitlines(keepends=True)
        fixed_lines = fixed.splitlines(keepends=True)
        diff = difflib.unified_diff(
            orig_lines,
            fixed_lines,
            fromfile=f"original.{language}",
            tofile=f"fixed.{language}",
            lineterm="",
        )
        return "".join(diff)
