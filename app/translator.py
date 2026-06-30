import os
import re
import threading
import time
from typing import Any, Dict, Optional

from huggingface_hub import hf_hub_download
from llama_cpp import Llama

from .config import SETTINGS, Settings


LANGUAGE_NAMES = {
    "auto": "the detected source language",
    "zh": "Chinese",
    "zh-cn": "Simplified Chinese",
    "zh-tw": "Traditional Chinese",
    "cn": "Simplified Chinese",
    "en": "English",
    "ja": "Japanese",
    "jp": "Japanese",
    "ko": "Korean",
    "fr": "French",
    "de": "German",
    "es": "Spanish",
    "it": "Italian",
    "pt": "Portuguese",
    "ru": "Russian",
    "ar": "Arabic",
    "vi": "Vietnamese",
    "th": "Thai",
    "id": "Indonesian",
}


class TranslationError(ValueError):
    pass


def language_label(value: Optional[str], fallback: str) -> str:
    if not value:
        return fallback
    normalized = value.strip()
    return LANGUAGE_NAMES.get(normalized.lower(), normalized)


def clean_translation(text: str) -> str:
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
    text = text.replace("<|im_end|>", "").replace("<|endoftext|>", "")
    text = text.strip()

    prefixes = (
        "Translation:",
        "Translated text:",
        "Here is the translation:",
        "译文：",
        "翻译：",
    )
    for prefix in prefixes:
        if text.lower().startswith(prefix.lower()):
            text = text[len(prefix) :].strip()
            break
    return text


def build_prompt(
    text: str,
    source_lang: str,
    target_lang: str,
    instructions: Optional[str] = None,
    glossary: Optional[Dict[str, str]] = None,
) -> str:
    source = language_label(source_lang, "the detected source language")
    target = language_label(target_lang, "English")

    instruction_block = ""
    if instructions:
        instruction_block = f"\nStyle or domain requirements:\n{instructions.strip()}\n"

    glossary_block = ""
    if glossary:
        pairs = "\n".join(f"- {src} => {dst}" for src, dst in glossary.items())
        glossary_block = f"\nRequired glossary:\n{pairs}\n"

    return (
        "<|im_start|>system\n"
        "You are a professional translation engine. Translate accurately and naturally.\n"
        "Rules:\n"
        "- Output only the translated text.\n"
        "- Preserve names, numbers, punctuation, line breaks, and formatting when possible.\n"
        "- Do not explain, summarize, add warnings, or include reasoning.\n"
        "- Do not output <think> tags.\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "/no_think\n"
        f"Translate from {source} to {target}."
        f"{instruction_block}"
        f"{glossary_block}"
        "\nText:\n"
        f"{text.strip()}\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
    )


class Translator:
    def __init__(self, settings: Settings = SETTINGS) -> None:
        self.settings = settings
        self._model: Optional[Llama] = None
        self._model_path: Optional[str] = None
        self._load_lock = threading.Lock()
        self._generate_lock = threading.Lock()

    @property
    def model_path(self) -> Optional[str]:
        return self._model_path

    def load(self) -> Llama:
        if self._model is not None:
            return self._model

        with self._load_lock:
            if self._model is not None:
                return self._model

            os.makedirs(self.settings.hf_cache_dir, exist_ok=True)
            token = os.getenv("HF_TOKEN") or os.getenv("HUGGING_FACE_HUB_TOKEN")
            self._model_path = hf_hub_download(
                repo_id=self.settings.model_repo,
                filename=self.settings.model_filename,
                cache_dir=self.settings.hf_cache_dir,
                token=token,
            )

            self._model = Llama(
                model_path=self._model_path,
                n_gpu_layers=self.settings.n_gpu_layers,
                n_ctx=self.settings.n_ctx,
                n_batch=self.settings.n_batch,
                n_threads=self.settings.n_threads,
                flash_attn=self.settings.flash_attn,
                use_mlock=self.settings.use_mlock,
                logits_all=False,
                verbose=self.settings.verbose,
            )
            return self._model

    def translate(
        self,
        text: str,
        source_lang: str = "auto",
        target_lang: str = "English",
        instructions: Optional[str] = None,
        glossary: Optional[Dict[str, str]] = None,
        max_tokens: Optional[int] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        min_p: Optional[float] = None,
    ) -> Dict[str, Any]:
        if not text or not text.strip():
            raise TranslationError("input.text is required")

        prompt = build_prompt(
            text=text,
            source_lang=source_lang,
            target_lang=target_lang,
            instructions=instructions,
            glossary=glossary,
        )
        llm = self.load()
        started = time.time()

        with self._generate_lock:
            result = llm.create_completion(
                prompt=prompt,
                max_tokens=max_tokens or self.settings.max_tokens,
                temperature=self.settings.temperature if temperature is None else temperature,
                top_p=self.settings.top_p if top_p is None else top_p,
                top_k=self.settings.top_k if top_k is None else top_k,
                min_p=self.settings.min_p if min_p is None else min_p,
                repeat_penalty=self.settings.repeat_penalty,
                stop=["<|im_end|>", "<|endoftext|>"],
            )

        raw_text = result["choices"][0]["text"]
        translation = clean_translation(raw_text)

        return {
            "translation": translation,
            "raw": raw_text.strip(),
            "model": self.settings.model_repo,
            "model_file": self.settings.model_filename,
            "quant": self.settings.model_quant,
            "latency_seconds": round(time.time() - started, 3),
            "usage": result.get("usage", {}),
        }

    def health(self) -> Dict[str, Any]:
        return {
            "ok": True,
            "loaded": self._model is not None,
            "model": self.settings.model_repo,
            "model_file": self.settings.model_filename,
            "quant": self.settings.model_quant,
            "model_path": self._model_path,
            "n_ctx": self.settings.n_ctx,
            "n_gpu_layers": self.settings.n_gpu_layers,
        }


translator = Translator()


def translate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    text = payload.get("text") or payload.get("prompt")
    source_lang = payload.get("source_lang") or payload.get("source") or "auto"
    target_lang = payload.get("target_lang") or payload.get("target") or "English"

    glossary = payload.get("glossary")
    if glossary is not None and not isinstance(glossary, dict):
        raise TranslationError("input.glossary must be an object like {\"term\": \"translation\"}")

    return translator.translate(
        text=text,
        source_lang=source_lang,
        target_lang=target_lang,
        instructions=payload.get("instructions"),
        glossary=glossary,
        max_tokens=payload.get("max_tokens"),
        temperature=payload.get("temperature"),
        top_p=payload.get("top_p"),
        top_k=payload.get("top_k"),
        min_p=payload.get("min_p"),
    )
