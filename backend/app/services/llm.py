"""模型网关客户端（OpenAI 兼容 /chat/completions）。"""

import httpx

from app.core.config import get_settings


class LLMError(RuntimeError):
    pass


def chat(messages: list[dict], model: str | None = None,
         max_tokens: int = 2000, temperature: float = 0.3, timeout: float = 120) -> str:
    settings = get_settings()
    if not settings.model_gateway_base_url or not settings.model_gateway_api_key:
        raise LLMError("模型网关未配置（MODEL_GATEWAY_BASE_URL / MODEL_GATEWAY_API_KEY）")

    url = f"{settings.model_gateway_base_url.rstrip('/')}/chat/completions"
    resp = httpx.post(
        url,
        headers={"Authorization": f"Bearer {settings.model_gateway_api_key}"},
        json={
            "model": model or settings.model_name,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": temperature,
        },
        timeout=timeout,
    )
    if resp.status_code != 200:
        raise LLMError(f"模型网关返回 {resp.status_code}: {resp.text[:300]}")
    data = resp.json()
    try:
        return data["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise LLMError(f"模型网关响应结构异常: {data}") from exc
