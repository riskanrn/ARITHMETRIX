import json
import os
import re

import httpx


GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
OLLAMA_OPENAI_BASE_URL = "http://127.0.0.1:11434/v1"
DEFAULT_OLLAMA_MODEL = "qwen3.5:4b"


class AIProvider:
    """Abstract interface for mathematical question-specification providers."""

    async def generate_spec(self, category, difficulty, recent_fingerprints, recent_prompts=None):
        raise NotImplementedError


class OpenAICompatibleProvider(AIProvider):
    """Adapter for providers exposing an OpenAI-compatible Chat Completions API."""

    def __init__(self, api_key, base_url, model, timeout=20, provider_label="AI"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = float(timeout)
        self.provider_label = provider_label

    async def generate_spec(self, category, difficulty, recent_fingerprints, recent_prompts=None):
        allowed = {
            "arithmetic": {
                "easy": ["add", "subtract", "multiply", "divide"],
                "medium": ["add_multiply", "multiply_subtract", "divide_add"],
                "hard": ["brackets", "double_product", "divide_add"],
            },
            "fraction": {
                "easy": ["add_same_denominator", "subtract_same_denominator"],
                "medium": ["add", "subtract"],
                "hard": ["multiply", "divide"],
            },
            "geometry": {
                "easy": ["square_area", "square_perimeter"],
                "medium": ["rectangle_area", "rectangle_perimeter", "triangle_area"],
                "hard": ["circle_area", "circle_circumference"],
            },
        }
        instructions = {
            "arithmetic": (
                "Return integer values using exactly the parameter keys listed below. "
                "Division must be exact and subtraction must not be negative."
            ),
            "fraction": (
                "Use numerator and denominator integer fields using exactly the parameter "
                "keys listed below. Denominators must be positive. Do not produce negative answers."
            ),
            "geometry": (
                "Use centimetres and exactly the parameter keys listed below. For circle "
                "questions use radius 7 or 14 and pi=22/7. Triangle area must be an integer."
            ),
        }
        required_fields = {
            "arithmetic": {
                "add": ["a", "b"], "subtract": ["a", "b"],
                "multiply": ["a", "b"], "divide": ["a", "b"],
                "add_multiply": ["a", "b", "c"],
                "multiply_subtract": ["a", "b", "c"],
                "divide_add": ["a", "b", "c"],
                "brackets": ["a", "b", "c"],
                "double_product": ["a", "b", "c", "d"],
            },
            "fraction": {
                "add_same_denominator": ["n1", "n2", "denominator"],
                "subtract_same_denominator": ["n1", "n2", "denominator"],
                "add": ["n1", "d1", "n2", "d2"],
                "subtract": ["n1", "d1", "n2", "d2"],
                "multiply": ["n1", "d1", "n2", "d2"],
                "divide": ["n1", "d1", "n2", "d2"],
            },
            "geometry": {
                "square_area": ["side"], "square_perimeter": ["side"],
                "rectangle_area": ["length", "width"],
                "rectangle_perimeter": ["length", "width"],
                "triangle_area": ["base", "height"],
                "circle_area": ["radius"],
                "circle_circumference": ["radius"],
            },
        }

        category = str(category).strip().lower()
        level = str(difficulty).strip().lower()
        if category not in allowed or level not in allowed[category]:
            raise ValueError("Unsupported category or difficulty requested from AI provider.")

        prompt = {
            "task": "Create one fresh mathematical question specification for a game.",
            "category": category,
            "difficulty": level,
            "allowed_kinds": allowed[category][level],
            "rules": instructions[category],
            "required_integer_fields_by_kind": required_fields[category],
            "recent_fingerprints_for_exact_duplicate_checks": recent_fingerprints[-60:],
            "recent_question_prompts_to_avoid": (recent_prompts or [])[-30:],
            "output_schema": {
                "kind": "one allowed kind",
                "values": "object containing only the integer parameters needed for that kind",
            },
            "important": [
                "Return one valid JSON object only. Do not wrap it in Markdown.",
                "Do not return the final answer, explanation, or answer choices; Python calculates them.",
                "Use valid, moderate-sized integers suitable for the selected difficulty.",
                "Do not repeat or lightly reword any question in recent_question_prompts_to_avoid.",
                "Choose a genuinely different operation or number combination whenever possible.",
                "Use only the requested category and difficulty. Do not add story text or units to values.",
            ],
        }

        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        body = {
            "model": self.model,
            "temperature": 0.9,
            "max_tokens": 256,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "You generate safe, mathematically valid question specifications. "
                        "Follow the allowed kinds and parameter rules exactly. Output JSON only."
                    ),
                },
                {"role": "user", "content": json.dumps(prompt, ensure_ascii=False)},
            ],
            "response_format": {"type": "json_object"},
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers=headers, json=body)
            response.raise_for_status()

        try:
            content = response.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise ValueError(f"{self.provider_label} returned an unexpected Chat Completions response.") from error

        if not isinstance(content, str):
            raise ValueError(f"{self.provider_label} returned non-text question content.")

        content = content.strip()
        if content.startswith("```"):
            content = re.sub(r"^```(?:json)?\s*|\s*```$", "", content, flags=re.IGNORECASE)
        result = json.loads(content)

        if not isinstance(result, dict) or "kind" not in result or "values" not in result:
            raise ValueError(f"{self.provider_label} returned an invalid question specification.")
        if not isinstance(result["values"], dict):
            raise ValueError(f"{self.provider_label} returned invalid question values.")
        return result



class OllamaProvider(OpenAICompatibleProvider):
    """Local Ollama provider using Ollama's OpenAI-compatible Chat Completions API.

    Ollama does not require an API key for local use. The compatibility endpoint
    expects an Authorization header in some OpenAI clients, so a harmless
    placeholder value is supplied internally and is never a real credential.
    """

    def __init__(
        self,
        base_url=OLLAMA_OPENAI_BASE_URL,
        model=DEFAULT_OLLAMA_MODEL,
        timeout=90,
    ):
        super().__init__(
            api_key="ollama",
            base_url=base_url,
            model=model,
            timeout=timeout,
            provider_label="Ollama",
        )

    async def check_connection(self):
        """Check whether the local Ollama server and configured model are ready."""
        root_url = self.base_url.rstrip("/")
        if root_url.endswith("/v1"):
            root_url = root_url[:-3]

        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                response = await client.get(f"{root_url}/api/tags")
                response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError):
            return {
                "reachable": False,
                "model_available": False,
                "message": (
                    "Ollama is not reachable at "
                    f"{root_url}. Start the Ollama application and try again."
                ),
            }

        models = payload.get("models", []) if isinstance(payload, dict) else []
        installed_names = {
            str(item.get("name") or item.get("model") or "").strip()
            for item in models
            if isinstance(item, dict)
        }
        model_available = self.model in installed_names

        if model_available:
            message = f"Ollama is running and model '{self.model}' is installed."
        else:
            message = (
                f"Ollama is running, but model '{self.model}' is not installed. "
                f"Run: ollama pull {self.model}"
            )

        return {
            "reachable": True,
            "model_available": model_available,
            "message": message,
            "installed_models": sorted(name for name in installed_names if name),
        }

def create_provider():
    """Build the selected provider. Ollama runs locally and needs no API key."""
    provider_name = os.getenv("AI_PROVIDER", "ollama").strip().lower()

    if provider_name in ("", "disabled", "none", "offline"):
        return None

    if provider_name in ("ollama", "local_ollama"):
        base_url = (
            os.getenv("OLLAMA_BASE_URL", "").strip()
            or os.getenv("AI_BASE_URL", OLLAMA_OPENAI_BASE_URL).strip()
        )
        model = (
            os.getenv("OLLAMA_MODEL", "").strip()
            or os.getenv("AI_MODEL", DEFAULT_OLLAMA_MODEL).strip()
        )
        if not base_url or not model:
            raise RuntimeError("Ollama requires a non-empty AI_BASE_URL and AI_MODEL.")
        return OllamaProvider(
            base_url=base_url,
            model=model,
            timeout=float(os.getenv("AI_TIMEOUT", "90")),
        )

    if provider_name in ("gemini", "google", "google_gemini"):
        api_key = (
            os.getenv("GEMINI_API_KEY", "").strip()
            or os.getenv("AI_API_KEY", "").strip()
        )
        if not api_key:
            return None
        base_url = os.getenv("AI_BASE_URL", GEMINI_OPENAI_BASE_URL).strip()
        model = os.getenv("AI_MODEL", DEFAULT_GEMINI_MODEL).strip()
        if not base_url or not model:
            raise RuntimeError("Gemini requires AI_BASE_URL and AI_MODEL to be non-empty.")
        return OpenAICompatibleProvider(
            api_key=api_key,
            base_url=base_url,
            model=model,
            timeout=float(os.getenv("AI_TIMEOUT", "20")),
            provider_label="Gemini",
        )

    if provider_name in ("openai_compatible", "custom"):
        api_key = os.getenv("AI_API_KEY", "").strip()
        base_url = os.getenv("AI_BASE_URL", "").strip()
        model = os.getenv("AI_MODEL", "").strip()
        if not all((api_key, base_url, model)):
            raise RuntimeError(
                "AI_PROVIDER=openai_compatible requires AI_API_KEY, AI_BASE_URL, and AI_MODEL."
            )
        return OpenAICompatibleProvider(
            api_key=api_key,
            base_url=base_url,
            model=model,
            timeout=float(os.getenv("AI_TIMEOUT", "20")),
            provider_label="Custom AI provider",
        )

    raise RuntimeError(
        f"Unsupported AI_PROVIDER '{provider_name}'. Use 'ollama', 'gemini', "
        "'openai_compatible', or 'disabled'."
    )
