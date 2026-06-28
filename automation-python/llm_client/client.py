from __future__ import annotations

import json
import logging
import os
import time
from datetime import UTC, datetime
from pathlib import Path

from llm_client.prompts import SystemPrompts, TaskType

log = logging.getLogger("llm_client")

# Provider: DeepSeek API oficial (cache hit nativo, 50x mais barato)
# Para usar: export LLM_API_KEY="sk-..."
DEEPSEEK_BASE_URL = "https://api.deepseek.com"

OPENAI_BASE_URL = os.environ.get("LLM_BASE_URL", DEEPSEEK_BASE_URL)
OPENAI_API_KEY = os.environ.get("LLM_API_KEY", "")
LLM_MODEL = os.environ.get("LLM_MODEL", "deepseek-chat")

# Preços por 1M tokens (DeepSeek API oficial)
# Cache hit é ~50x mais barato que cache miss
COST_PER_MILLION = {
    "deepseek-chat": {
        "input_cache_hit": 0.0028,
        "input_cache_miss": 0.14,
        "output": 0.28,
    },
    "deepseek-reasoner": {
        "input_cache_hit": 0.0007,
        "input_cache_miss": 0.14,
        "output": 0.28,
    },
    "deepseek-ai/deepseek-v4-flash": {
        "input_cache_hit": 0.0028,
        "input_cache_miss": 0.14,
        "output": 0.28,
    },
}

COST_DEFAULT = {"input_cache_hit": 0.003, "input_cache_miss": 0.30, "output": 0.60}

log_path = Path(os.environ.get("LLM_LOG_PATH", str(Path(__file__).parent.parent / "data" / "llm_usage.jsonl")))


class LLMClient:
    def __init__(
        self,
        base_url: str = OPENAI_BASE_URL,
        api_key: str = OPENAI_API_KEY,
        model: str = LLM_MODEL,
        timeout: int = 30,
    ):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = timeout
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(base_url=self.base_url, api_key=self.api_key, timeout=self.timeout)
        return self._client

    def summarize_alert(self, alert_text: str) -> str:
        return self._call(TaskType.SUMMARIZE_ALERT, alert_text, max_tokens=200)

    def assist_rule(self, prompt: str) -> str:
        return self._call(TaskType.ASSIST_RULE, prompt, max_tokens=1000)

    def generate_doc(self, prompt: str) -> str:
        return self._call(TaskType.GENERATE_DOC, prompt, max_tokens=2000)

    def analyze_logs(self, logs: str) -> str:
        return self._call(TaskType.ANALYZE_LOG, logs, max_tokens=500)

    def daily_report(self, data: str) -> str:
        return self._call(TaskType.REPORT_DAILY, data, max_tokens=1500)

    def _call(self, task: TaskType, user_content: str, max_tokens: int = 500) -> str:
        system_prompt = SystemPrompts.get(task)
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_content},
        ]

        start = time.time()
        try:
            completion = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.3,
                max_tokens=max_tokens,
            )
        except Exception as e:
            log.error(f"LLM call failed ({task}): {e}")
            return f"[LLM error: {e}]"

        elapsed = time.time() - start
        msg = completion.choices[0].message
        usage = completion.usage

        cache_hit_tokens = 0
        if usage.prompt_tokens_details and hasattr(usage.prompt_tokens_details, "cached_tokens"):
            cache_hit_tokens = usage.prompt_tokens_details.cached_tokens or 0

        cache_miss = usage.prompt_tokens - cache_hit_tokens
        costs = COST_PER_MILLION.get(self.model, COST_DEFAULT)
        cost = (cache_miss * costs["input_cache_miss"] + cache_hit_tokens * costs["input_cache_hit"] + usage.completion_tokens * costs["output"]) / 1_000_000

        entry = {
            "timestamp": datetime.now(UTC).isoformat(),
            "model": self.model,
            "task": task.value,
            "tokens_input": usage.prompt_tokens,
            "tokens_cache_hit": cache_hit_tokens,
            "tokens_output": usage.completion_tokens,
            "cost_usd": round(cost, 6),
            "elapsed_s": round(elapsed, 2),
            "cache_ratio": round(cache_hit_tokens / max(usage.prompt_tokens, 1) * 100, 1),
        }

        log_path.parent.mkdir(parents=True, exist_ok=True)
        with open(log_path, "a") as f:
            f.write(json.dumps(entry) + "\n")

        log.info(f"LLM {task.value}: {usage.prompt_tokens}in/{usage.completion_tokens}out "
                 f"cache={cache_hit_tokens} ${cost:.6f} ({entry['cache_ratio']}%)")

        return msg.content or ""


def get_client(**kwargs) -> LLMClient:
    return LLMClient(**kwargs)
