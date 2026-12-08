"""Amazon Bedrock provider using the Converse API.

Structured output is obtained by forcing a single tool call whose input schema
is the Pydantic schema; the tool input is the answer. This works for every
Bedrock model that supports tool use (Claude, Nova, Llama 3.1+, Mistral Large).
"""

from __future__ import annotations

import asyncio
import json

from .base import LLMError, LLMProvider, RawCompletion

_TOOL_NAME = "submit_answer"


class BedrockProvider(LLMProvider):
    name = "bedrock"

    def __init__(self, model: str, region: str, **kwargs) -> None:
        super().__init__(model, **kwargs)
        try:
            import boto3
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise LLMError("Install boto3 to use the Bedrock provider") from exc
        self._client = boto3.client("bedrock-runtime", region_name=region)

    async def _complete(self, system: str, user: str, json_schema: dict) -> RawCompletion:
        request = {
            "modelId": self.model,
            "system": [{"text": system}],
            "messages": [{"role": "user", "content": [{"text": user}]}],
            "inferenceConfig": {"temperature": self.temperature, "maxTokens": 4096},
            "toolConfig": {
                "tools": [
                    {
                        "toolSpec": {
                            "name": _TOOL_NAME,
                            "description": "Submit the final answer.",
                            "inputSchema": {"json": json_schema},
                        }
                    }
                ],
                "toolChoice": {"tool": {"name": _TOOL_NAME}},
            },
        }
        try:
            response = await asyncio.to_thread(self._client.converse, **request)
        except Exception as exc:  # botocore raises many ClientError subclasses
            raise LLMError(f"Bedrock request failed: {exc}") from exc

        usage = response.get("usage", {})
        for block in response["output"]["message"]["content"]:
            if "toolUse" in block:
                return RawCompletion(
                    text=json.dumps(block["toolUse"]["input"]),
                    input_tokens=usage.get("inputTokens", 0),
                    output_tokens=usage.get("outputTokens", 0),
                )
        text = "".join(b.get("text", "") for b in response["output"]["message"]["content"])
        return RawCompletion(text, usage.get("inputTokens", 0), usage.get("outputTokens", 0))

    async def health(self) -> str:
        return "configured"
