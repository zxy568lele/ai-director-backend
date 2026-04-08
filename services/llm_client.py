"""
统一异步 LLM 客户端
支持：DeepSeek / OpenAI / Anthropic / Kimi / 豆包 / 通义千问
特性：
  - 统一接口 call() / stream()
  - 自动重试（指数退避，最多3次）
  - 超时控制（默认 60s，可覆盖）
  - 流式输出（SSE）
  - 模型路由（model_id → provider）
  - 用量统计
"""
import asyncio
import json
import os
import time
from typing import AsyncIterator, Dict, Any, Optional, List

import httpx


# ==================== 模型路由表 ====================
# model_id → (provider, api_base, model_name, api_key_env)
MODEL_ROUTES: Dict[str, tuple] = {
    # DeepSeek
    "deepseek-chat":    ("deepseek",   "https://api.deepseek.com",                    "deepseek-chat",                "DEEPSEEK_API_KEY"),
    "deepseek-r1":      ("deepseek",   "https://api.deepseek.com",                    "deepseek-reasoner",            "DEEPSEEK_API_KEY"),
    # OpenAI
    "gpt-4o":           ("openai",     "https://api.openai.com/v1",                   "gpt-4o",                       "OPENAI_API_KEY"),
    "gpt-4o-mini":      ("openai",     "https://api.openai.com/v1",                   "gpt-4o-mini",                  "OPENAI_API_KEY"),
    "gpt-5.2":          ("openai",     "https://api.openai.com/v1",                   "gpt-4o",                       "OPENAI_API_KEY"),  # 占位，上线后更新
    "gpt-5.1":          ("openai",     "https://api.openai.com/v1",                   "gpt-4o",                       "OPENAI_API_KEY"),
    "gpt-5.4":          ("openai",     "https://api.openai.com/v1",                   "gpt-4o-mini",                  "OPENAI_API_KEY"),
    # Anthropic
    "claude-3-5-sonnet":("anthropic",  "https://api.anthropic.com",                   "claude-3-5-sonnet-20241022",   "ANTHROPIC_API_KEY"),
    "claude-opus-4":    ("anthropic",  "https://api.anthropic.com",                   "claude-opus-4-5",              "ANTHROPIC_API_KEY"),
    "claude-sonnet-4":  ("anthropic",  "https://api.anthropic.com",                   "claude-sonnet-4-5",            "ANTHROPIC_API_KEY"),
    # Kimi (Moonshot)
    "kimi":             ("kimi",       "https://api.moonshot.cn/v1",                  "moonshot-v1-8k",               "MOONSHOT_API_KEY"),
    "kimi-32k":         ("kimi",       "https://api.moonshot.cn/v1",                  "moonshot-v1-32k",              "MOONSHOT_API_KEY"),
    "kimi-128k":        ("kimi",       "https://api.moonshot.cn/v1",                  "moonshot-v1-128k",             "MOONSHOT_API_KEY"),
    # 豆包
    "doubao-pro":       ("doubao",     "https://ark.cn-beijing.volces.com/api/v3",    "doubao-pro-32k",               "DOUBAO_API_KEY"),
    # 通义千问
    "qwen-max":         ("qwen",       "https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-max",              "DASHSCOPE_API_KEY"),
    "qwen-plus":        ("qwen",       "https://dashscope.aliyuncs.com/compatible-mode/v1", "qwen-plus",             "DASHSCOPE_API_KEY"),
}

# OpenAI 兼容格式的 provider（直接复用 openai 调用逻辑）
OPENAI_COMPAT_PROVIDERS = {"openai", "deepseek", "kimi", "doubao", "qwen"}


class LLMError(Exception):
    """LLM 调用错误"""
    def __init__(self, message: str, status_code: int = 0, provider: str = ""):
        super().__init__(message)
        self.status_code = status_code
        self.provider = provider


class LLMClient:
    """
    统一异步 LLM 客户端

    用法：
        client = LLMClient()
        result = await client.call("kimi", "你是导演助手", "帮我写一个分镜")
        async for chunk in client.stream("deepseek-chat", system, user):
            print(chunk, end="", flush=True)
    """

    def __init__(
        self,
        timeout: float = 60.0,
        max_retries: int = 3,
        retry_delay: float = 1.0,
    ):
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay

    # ==================== 公共接口 ====================

    async def call(
        self,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
        extra_messages: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        """
        非流式调用，返回完整响应。

        Returns:
            {success, content, model, provider, usage, latency_ms}
        """
        route = self._resolve_route(model_id)
        provider = route["provider"]
        t0 = time.monotonic()

        for attempt in range(self.max_retries):
            try:
                if provider == "anthropic":
                    result = await self._call_anthropic(
                        route, system_prompt, user_prompt,
                        temperature, max_tokens, extra_messages
                    )
                else:
                    result = await self._call_openai_compat(
                        route, system_prompt, user_prompt,
                        temperature, max_tokens, extra_messages
                    )
                result["latency_ms"] = int((time.monotonic() - t0) * 1000)
                result["model_id"] = model_id
                return result

            except LLMError as e:
                if e.status_code in (429, 503) and attempt < self.max_retries - 1:
                    wait = self.retry_delay * (2 ** attempt)
                    await asyncio.sleep(wait)
                    continue
                raise
            except httpx.TimeoutException:
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                    continue
                raise LLMError(f"请求超时（{self.timeout}s）", provider=provider)

        raise LLMError("超过最大重试次数", provider=provider)

    async def stream(
        self,
        model_id: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.7,
        max_tokens: int = 4000,
    ) -> AsyncIterator[str]:
        """
        流式调用，逐 token yield 文本片段。

        用法：
            async for chunk in client.stream(...):
                yield f"data: {chunk}\\n\\n"
        """
        route = self._resolve_route(model_id)
        provider = route["provider"]

        if provider == "anthropic":
            async for chunk in self._stream_anthropic(route, system_prompt, user_prompt, temperature, max_tokens):
                yield chunk
        else:
            async for chunk in self._stream_openai_compat(route, system_prompt, user_prompt, temperature, max_tokens):
                yield chunk

    # ==================== 路由解析 ====================

    def _resolve_route(self, model_id: str) -> Dict[str, Any]:
        """解析 model_id → 路由配置"""
        # 精确匹配
        if model_id in MODEL_ROUTES:
            provider, api_base, model_name, key_env = MODEL_ROUTES[model_id]
            api_key = os.getenv(key_env, "")
            return {
                "provider": provider,
                "api_base": api_base,
                "model_name": model_name,
                "api_key": api_key,
                "key_env": key_env,
            }

        # 前缀匹配（兜底）
        if model_id.startswith("deepseek"):
            return self._resolve_route("deepseek-chat")
        if model_id.startswith("gpt"):
            return self._resolve_route("gpt-4o")
        if model_id.startswith("claude"):
            return self._resolve_route("claude-3-5-sonnet")
        if model_id.startswith("kimi") or model_id.startswith("moonshot"):
            return self._resolve_route("kimi")
        if model_id.startswith("doubao"):
            return self._resolve_route("doubao-pro")
        if model_id.startswith("qwen"):
            return self._resolve_route("qwen-max")

        # 未知模型 → 默认 DeepSeek
        return self._resolve_route("deepseek-chat")

    # ==================== OpenAI 兼容格式 ====================

    async def _call_openai_compat(
        self,
        route: Dict,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        extra_messages: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        api_key = route["api_key"]
        if not api_key:
            raise LLMError(
                f"API Key 未配置，请设置环境变量 {route['key_env']}",
                provider=route["provider"]
            )

        messages = [{"role": "system", "content": system_prompt}]
        if extra_messages:
            messages.extend(extra_messages)
        messages.append({"role": "user", "content": user_prompt})

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{route['api_base']}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": route["model_name"],
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                },
            )

        if resp.status_code != 200:
            raise LLMError(
                f"{route['provider']} API 错误 {resp.status_code}: {resp.text[:300]}",
                status_code=resp.status_code,
                provider=route["provider"],
            )

        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return {
            "success": True,
            "content": content,
            "model": route["model_name"],
            "provider": route["provider"],
            "usage": data.get("usage", {}),
        }

    async def _stream_openai_compat(
        self,
        route: Dict,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> AsyncIterator[str]:
        api_key = route["api_key"]
        if not api_key:
            raise LLMError(f"API Key 未配置: {route['key_env']}", provider=route["provider"])

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{route['api_base']}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": route["model_name"],
                    "messages": messages,
                    "temperature": temperature,
                    "max_tokens": max_tokens,
                    "stream": True,
                },
            ) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    raise LLMError(
                        f"{route['provider']} 流式错误 {resp.status_code}: {body[:200]}",
                        status_code=resp.status_code,
                        provider=route["provider"],
                    )
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    if data_str == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data["choices"][0].get("delta", {})
                        chunk = delta.get("content", "")
                        if chunk:
                            yield chunk
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue

    # ==================== Anthropic ====================

    async def _call_anthropic(
        self,
        route: Dict,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
        extra_messages: Optional[List[Dict]] = None,
    ) -> Dict[str, Any]:
        api_key = route["api_key"]
        if not api_key:
            raise LLMError(f"ANTHROPIC_API_KEY 未配置", provider="anthropic")

        messages = []
        if extra_messages:
            messages.extend(extra_messages)
        messages.append({"role": "user", "content": user_prompt})

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                f"{route['api_base']}/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": route["model_name"],
                    "max_tokens": max_tokens,
                    "system": system_prompt,
                    "messages": messages,
                    "temperature": temperature,
                },
            )

        if resp.status_code != 200:
            raise LLMError(
                f"Anthropic API 错误 {resp.status_code}: {resp.text[:300]}",
                status_code=resp.status_code,
                provider="anthropic",
            )

        data = resp.json()
        content = data["content"][0]["text"]
        return {
            "success": True,
            "content": content,
            "model": route["model_name"],
            "provider": "anthropic",
            "usage": data.get("usage", {}),
        }

    async def _stream_anthropic(
        self,
        route: Dict,
        system_prompt: str,
        user_prompt: str,
        temperature: float,
        max_tokens: int,
    ) -> AsyncIterator[str]:
        api_key = route["api_key"]
        if not api_key:
            raise LLMError("ANTHROPIC_API_KEY 未配置", provider="anthropic")

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{route['api_base']}/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "Content-Type": "application/json",
                },
                json={
                    "model": route["model_name"],
                    "max_tokens": max_tokens,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_prompt}],
                    "temperature": temperature,
                    "stream": True,
                },
            ) as resp:
                if resp.status_code != 200:
                    body = await resp.aread()
                    raise LLMError(
                        f"Anthropic 流式错误 {resp.status_code}: {body[:200]}",
                        status_code=resp.status_code,
                        provider="anthropic",
                    )
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data_str = line[5:].strip()
                    try:
                        data = json.loads(data_str)
                        if data.get("type") == "content_block_delta":
                            chunk = data.get("delta", {}).get("text", "")
                            if chunk:
                                yield chunk
                    except (json.JSONDecodeError, KeyError):
                        continue


# ==================== 全局单例 ====================
_client: Optional[LLMClient] = None


def get_llm_client() -> LLMClient:
    """获取全局 LLM 客户端单例"""
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
