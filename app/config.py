import os
from dataclasses import dataclass


def env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return int(value)


def env_float(name: str, default: float) -> float:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return float(value)


@dataclass(frozen=True)
class Settings:
    model_repo: str
    model_basename: str
    model_quant: str
    model_filename: str
    hf_cache_dir: str
    n_gpu_layers: int
    n_ctx: int
    n_batch: int
    n_threads: int
    flash_attn: bool
    use_mlock: bool
    verbose: bool
    max_tokens: int
    temperature: float
    top_p: float
    top_k: int
    min_p: float
    repeat_penalty: float
    preload_model: bool


def load_settings() -> Settings:
    model_repo = os.getenv(
        "MODEL_REPO",
        "HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive",
    )
    model_basename = os.getenv(
        "MODEL_BASENAME",
        "Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive",
    )
    model_quant = os.getenv("MODEL_QUANT", "Q4_K_P")
    model_filename = os.getenv("MODEL_FILENAME") or f"{model_basename}-{model_quant}.gguf"

    return Settings(
        model_repo=model_repo,
        model_basename=model_basename,
        model_quant=model_quant,
        model_filename=model_filename,
        hf_cache_dir=os.getenv("HF_HOME", "/runpod-volume/hf-cache"),
        n_gpu_layers=env_int("N_GPU_LAYERS", -1),
        n_ctx=env_int("N_CTX", 32768),
        n_batch=env_int("N_BATCH", 1024),
        n_threads=env_int("N_THREADS", 8),
        flash_attn=env_bool("FLASH_ATTN", True),
        use_mlock=env_bool("USE_MLOCK", False),
        verbose=env_bool("LLAMA_VERBOSE", False),
        max_tokens=env_int("MAX_TOKENS", 2048),
        temperature=env_float("TEMPERATURE", 0.1),
        top_p=env_float("TOP_P", 0.9),
        top_k=env_int("TOP_K", 20),
        min_p=env_float("MIN_P", 0.0),
        repeat_penalty=env_float("REPEAT_PENALTY", 1.05),
        preload_model=env_bool("PRELOAD_MODEL", True),
    )


SETTINGS = load_settings()
