"""
Model Router — picks the cheapest/best Fireworks AI model per task.
Uses Gemma 3 as primary (cost-efficient), falls back to Llama 3.3 70B for complex tasks.
"""

from __future__ import annotations
import os
from openai import AsyncOpenAI
from loguru import logger


class ModelRouter:
    """
    Intelligent routing layer that selects the optimal Fireworks AI model
    based on task complexity and cost efficiency.

    Strategy:
      - Simple classification / short answers → Gemma 3 27B (cheaper)
      - Complex reasoning / code generation  → Llama 3.3 70B (powerful)
    """

    MODELS = {
        "gemma3_27b": "accounts/fireworks/models/deepseek-v4-pro",
        "llama3_70b": "accounts/fireworks/models/deepseek-v4-pro",
        "gemma3_9b":  "accounts/fireworks/models/glm-5p2",
    }

    COMPLEXITY_THRESHOLD = 500  # chars — above this, use 70B model

    def __init__(self):
        api_key = os.environ.get("FIREWORKS_API_KEY", "")
        base_url = os.environ.get("FIREWORKS_BASE_URL", "https://api.fireworks.ai/inference/v1")

        self.api_configured = bool(api_key)
        self.client = AsyncOpenAI(
            api_key=api_key or "dummy-key",
            base_url=base_url,
        )
        self.primary_model = os.environ.get("PRIMARY_MODEL", self.MODELS["gemma3_27b"])
        self.fallback_model = os.environ.get("FALLBACK_MODEL", self.MODELS["llama3_70b"])

        if self.api_configured:
            logger.info(f"ModelRouter initialized | primary={self.primary_model}")
        else:
            logger.warning("ModelRouter initialized WITHOUT API key — AI features will return fallback responses")

    def select_model(self, prompt: str, task_type: str = "analysis") -> str:
        """
        Route to the cheapest model that can handle the task.

        Rules:
          - 'chat' always uses Gemma 3 27B (fast, cheap)
          - 'fix' always uses Llama 3.3 70B (better code generation)
          - 'analysis' uses Gemma 3 27B unless prompt > threshold
        """
        if task_type == "fix":
            model = self.fallback_model
        elif task_type == "chat":
            model = self.MODELS["gemma3_27b"]
        elif len(prompt) > self.COMPLEXITY_THRESHOLD:
            model = self.fallback_model
        else:
            model = self.primary_model

        logger.debug(f"Routing task_type={task_type}, len={len(prompt)} → {model.split('/')[-1]}")
        return model

    async def complete(
        self,
        messages: list[dict],
        task_type: str = "analysis",
        temperature: float = 0.1,
        max_tokens: int = 2048,
    ) -> tuple[str, str, int]:
        """
        Send completion request to selected Fireworks AI model.

        Returns:
            (content, model_used, tokens_used)
        """
        if not self.api_configured:
            logger.warning("Fireworks AI not configured — returning fallback response")
            return (
                '{"vulnerabilities": [], "error": "FIREWORKS_API_KEY not configured. Set the environment variable to enable AI features."}',
                "none",
                0,
            )

        prompt_text = " ".join(m.get("content", "") for m in messages)
        model = self.select_model(prompt_text, task_type)

        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            content = response.choices[0].message.content or ""
            tokens = response.usage.total_tokens if response.usage else 0
            logger.success(f"Completion OK | model={model.split('/')[-1]} tokens={tokens}")
            return content, model, tokens

        except Exception as e:
            logger.error(f"Fireworks AI error: {e}")
            # Return a safe fallback response
            return (
                '{"vulnerabilities": [], "error": "Model unavailable — check API key"}',
                model,
                0,
            )
