import asyncio
from typing import Optional, Dict, Any
import json
import httpx

class UnsupportedProviderError(Exception):
    pass


def _missing_dependency(provider: str, package: str) -> UnsupportedProviderError:
    return UnsupportedProviderError(
        f"Provider '{provider}' requires the optional package '{package}', which is not installed in this deployment."
    )


# Shared Connection Pool configuration for HTTPX AsyncClient
_HTTPX_LIMITS = httpx.Limits(max_keepalive_connections=30, max_connections=100, keepalive_expiry=60.0)
_HTTPX_TIMEOUT = httpx.Timeout(120.0, connect=15.0)

# Global client cache to reuse HTTP connection pools across API calls
_CLIENT_CACHE: Dict[str, Any] = {}
_SHARED_HTTP_CLIENT: Optional[httpx.AsyncClient] = None


def get_shared_httpx_client() -> httpx.AsyncClient:
    global _SHARED_HTTP_CLIENT
    if _SHARED_HTTP_CLIENT is None or _SHARED_HTTP_CLIENT.is_closed:
        _SHARED_HTTP_CLIENT = httpx.AsyncClient(limits=_HTTPX_LIMITS, timeout=_HTTPX_TIMEOUT)
    return _SHARED_HTTP_CLIENT


class AIClient:
    def __init__(self, provider: str, model: str, api_key: str):
        self.provider = provider.lower()
        self.model = model
        self.api_key = api_key

    def _get_cache_key(self, base_url: Optional[str] = None) -> str:
        return f"{self.provider}:{self.api_key}:{base_url or ''}"

    async def complete(self, system: str, user: str) -> str:
        try:
            if self.provider == "openai":
                return await self._openai_complete(system, user)
            elif self.provider == "openrouter":
                return await self._openrouter_complete(system, user)
            elif self.provider == "anthropic":
                return await self._anthropic_complete(system, user)
            elif self.provider == "google":
                return await self._google_complete(system, user)
            elif self.provider == "mistral":
                return await self._mistral_complete(system, user)
            elif self.provider == "groq":
                return await self._groq_complete(system, user)
            else:
                raise UnsupportedProviderError(f"Provider {self.provider} not supported")
        except httpx.ReadTimeout:
            raise RuntimeError(
                f"AI provider '{self.provider}' timed out. The model may be overloaded – try again or use a faster model."
            )
        except httpx.ConnectError:
            raise RuntimeError(
                f"Could not connect to '{self.provider}' API. Check your network and API key."
            )
        except httpx.PoolTimeout:
            raise RuntimeError(
                f"Connection pool exhausted for '{self.provider}'. Too many concurrent requests – please retry."
            )

    async def _openai_complete(self, system: str, user: str) -> str:
        cache_key = self._get_cache_key()
        if cache_key not in _CLIENT_CACHE:
            from openai import AsyncOpenAI
            _CLIENT_CACHE[cache_key] = AsyncOpenAI(
                api_key=self.api_key,
                http_client=get_shared_httpx_client(),
            )
        client = _CLIENT_CACHE[cache_key]
        response = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            response_format={"type": "json_object"} if "json" in system.lower() or "json" in user.lower() else None
        )
        return response.choices[0].message.content

    async def _openrouter_complete(self, system: str, user: str) -> str:
        """Call OpenRouter through its OpenAI-compatible chat API."""
        base_url = "https://openrouter.ai/api/v1"
        cache_key = self._get_cache_key(base_url)
        if cache_key not in _CLIENT_CACHE:
            from openai import AsyncOpenAI
            _CLIENT_CACHE[cache_key] = AsyncOpenAI(
                api_key=self.api_key,
                base_url=base_url,
                default_headers={
                    "HTTP-Referer": "https://aditya00732051-alfa.hf.space",
                    "X-OpenRouter-Title": "Resume AI",
                },
                http_client=get_shared_httpx_client(),
            )
        client = _CLIENT_CACHE[cache_key]
        response = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            response_format={"type": "json_object"}
            if "json" in system.lower() or "json" in user.lower()
            else None,
        )
        return response.choices[0].message.content

    async def _anthropic_complete(self, system: str, user: str) -> str:
        cache_key = self._get_cache_key()
        if cache_key not in _CLIENT_CACHE:
            from anthropic import AsyncAnthropic
            _CLIENT_CACHE[cache_key] = AsyncAnthropic(
                api_key=self.api_key,
                http_client=get_shared_httpx_client(),
            )
        client = _CLIENT_CACHE[cache_key]
        response = await client.messages.create(
            model=self.model,
            max_tokens=4000,
            system=system,
            messages=[
                {"role": "user", "content": user}
            ]
        )
        return response.content[0].text

    async def _google_complete(self, system: str, user: str) -> str:
        import google.generativeai as genai
        genai.configure(api_key=self.api_key)
        
        # Use JSON mode if requested in system or user prompt
        use_json = "json" in system.lower() or "json" in user.lower()
        generation_config = {"response_mime_type": "application/json"} if use_json else None
        
        model = genai.GenerativeModel(self.model, system_instruction=system)
        response = await model.generate_content_async(
            user, 
            generation_config=generation_config
        )
        return response.text

    async def _mistral_complete(self, system: str, user: str) -> str:
        try:
            from mistralai.async_client import MistralAsyncClient
            from mistralai.models.chat_completion import ChatMessage
        except ImportError as exc:
            raise _missing_dependency("mistral", "mistralai") from exc

        cache_key = self._get_cache_key()
        if cache_key not in _CLIENT_CACHE:
            _CLIENT_CACHE[cache_key] = MistralAsyncClient(api_key=self.api_key)
        client = _CLIENT_CACHE[cache_key]

        response = await client.chat(
            model=self.model,
            messages=[
                ChatMessage(role="system", content=system),
                ChatMessage(role="user", content=user)
            ]
        )
        return response.choices[0].message.content

    async def _groq_complete(self, system: str, user: str) -> str:
        try:
            from groq import AsyncGroq
        except ImportError as exc:
            raise _missing_dependency("groq", "groq") from exc

        cache_key = self._get_cache_key()
        if cache_key not in _CLIENT_CACHE:
            _CLIENT_CACHE[cache_key] = AsyncGroq(
                api_key=self.api_key,
                http_client=get_shared_httpx_client(),
            )
        client = _CLIENT_CACHE[cache_key]

        response = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            response_format={"type": "json_object"} if "json" in system.lower() or "json" in user.lower() else None
        )
        return response.choices[0].message.content

