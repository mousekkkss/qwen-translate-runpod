import runpod

from .config import SETTINGS
from .translator import TranslationError, translate_payload, translator


def handler(job):
    payload = job.get("input") or {}
    try:
        return translate_payload(payload)
    except TranslationError as exc:
        return {"error": str(exc)}


if SETTINGS.preload_model:
    translator.load()


runpod.serverless.start({"handler": handler})
