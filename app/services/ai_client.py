import asyncio
from typing import Optional
import json

class UnsupportedProviderError(Exception):
    pass


def _missing_dependency(provider: str, package: str) -> UnsupportedProviderError:
    return UnsupportedProviderError(
        f"Provider '{provider}' requires the optional package '{package}', which is not installed in this deployment."
    )

class AIClient:
    def __init__(self, provider: str, model: str, api_key: str):
        self.provider = provider.lower()
        self.model = model
        self.api_key = api_key

    async def complete(self, system: str, user: str) -> str:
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

    async def _openai_complete(self, system: str, user: str) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self.api_key)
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
        from openai import AsyncOpenAI

        client = AsyncOpenAI(
            api_key=self.api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": "https://aditya00732051-alfa.hf.space",
                "X-OpenRouter-Title": "Resume AI",
            },
        )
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
        from anthropic import AsyncAnthropic
        client = AsyncAnthropic(api_key=self.api_key)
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
        client = MistralAsyncClient(api_key=self.api_key)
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
        client = AsyncGroq(api_key=self.api_key)
        response = await client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            response_format={"type": "json_object"} if "json" in system.lower() or "json" in user.lower() else None
        )
        return response.choices[0].message.content
