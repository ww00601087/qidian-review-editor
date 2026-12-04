"""OpenAI 兼容接口的最小客户端（只用标准库）。"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request


class LLMError(RuntimeError):
    pass


def config_from_env() -> dict:
    return {
        "api_key": os.environ.get("OPENAI_API_KEY", ""),
        "base_url": os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        "model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
    }


def chat(
    messages: list[dict],
    model: str,
    base_url: str,
    api_key: str,
    timeout: int = 180,
    temperature: float = 0.3,
) -> str:
    if not api_key:
        raise LLMError("缺少 API Key。设置 OPENAI_API_KEY，或改用 --prompt-only 自己粘到任意模型。")

    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "stream": False,
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:500]
        raise LLMError(f"接口返回 {e.code}：{body}") from e
    except urllib.error.URLError as e:
        raise LLMError(f"连不上接口：{e.reason}") from e

    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError) as e:
        raise LLMError(f"返回格式不对：{str(data)[:300]}") from e
