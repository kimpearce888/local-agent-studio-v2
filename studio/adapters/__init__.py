"""AI engine adapters: one internal message model, every engine behind it.

Public contract (spec 8.1):
- ``ChatCompletionsAdapter`` / ``ResponsesAdapter`` - OpenAI-compatible
  routes over stdlib HTTP, full history every call, streamed chunks out.
- ``probe`` - the capability probe (at most eight small requests).
- ``detect`` - find LM Studio / Unsloth Studio / Ollama / llama.cpp / vLLM
  on this computer.
- ``ProviderError`` - every failure with a stable code, one message each.
"""

from .chat import ChatCompletionsAdapter, ResponsesAdapter
from .detect import DetectedApp, PRESETS, detect, list_models
from .errors import CODES, MESSAGES, ProviderError
from .messages import ChatRequest, Chunk, EngineAdapter, Message
from .probe import Capabilities, probe

__all__ = [
    "ChatCompletionsAdapter",
    "ResponsesAdapter",
    "EngineAdapter",
    "ChatRequest",
    "Message",
    "Chunk",
    "ProviderError",
    "CODES",
    "MESSAGES",
    "Capabilities",
    "probe",
    "detect",
    "DetectedApp",
    "PRESETS",
    "list_models",
]
