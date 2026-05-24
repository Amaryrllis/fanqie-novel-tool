from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


class LLMError(RuntimeError):
    pass


class OpenAICompatibleChatClient:
    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_seconds: int | None = None,
    ) -> None:
        self.api_key = api_key or os.getenv("NOVEL_LLM_API_KEY", "")
        self.base_url = (base_url or os.getenv("NOVEL_LLM_BASE_URL", "https://api.openai.com")).rstrip("/")
        self.model = model or os.getenv("NOVEL_LLM_MODEL", "")
        self.timeout_seconds = timeout_seconds or int(os.getenv("NOVEL_LLM_TIMEOUT_SECONDS", "120"))

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.model)

    def generate(self, system_prompt: str, user_prompt: str, max_tokens: int = 6000) -> str:
        if not self.configured:
            raise LLMError("未配置 NOVEL_LLM_API_KEY 或 NOVEL_LLM_MODEL。")

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.8,
            "max_tokens": max_tokens,
        }
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/v1/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                data = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise LLMError(f"LLM 请求失败: {exc}") from exc

        try:
            return data["choices"][0]["message"]["content"].strip()
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"LLM 响应格式异常: {data}") from exc

