# Qwen Translate RunPod

RunPod-ready translation service for:

```text
HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive
```

The image does not bundle the GGUF weights. It downloads the selected file from Hugging Face on first boot and caches it under `/runpod-volume/hf-cache`, so a RunPod network volume will make restarts much faster.

## Default Model

The default is the strongest balanced option:

```env
MODEL_QUANT=Q4_K_P
```

That downloads:

```text
Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-Q4_K_P.gguf
```

It is about 23 GB and should be run on an A40 48 GB, RTX 6000 Ada, A100, H100, or better.

## Highest Quality Mode

For maximum quality, use an 80 GB GPU and set:

```env
MODEL_QUANT=Q8_K_P
N_CTX=32768
```

For 48 GB GPUs, `Q5_K_P` or `Q6_K_P` can work depending on context length. If you hit CUDA out-of-memory, lower `N_CTX` first.

## Docker Image

After the GitHub Action finishes:

```text
ghcr.io/mousekkkss/qwen-translate-runpod:latest
```

If RunPod cannot pull it, make the GHCR package public in GitHub Packages, or add GitHub Container Registry credentials in RunPod.

## RunPod Serverless

Use a custom Docker image:

```text
ghcr.io/mousekkkss/qwen-translate-runpod:latest
```

Recommended settings:

```text
GPU: A40 48GB or better
Container disk: 80 GB minimum
Network volume: recommended
```

Environment variables:

```env
SERVICE_MODE=serverless
MODEL_REPO=HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive
MODEL_QUANT=Q4_K_P
N_GPU_LAYERS=-1
N_CTX=32768
N_BATCH=1024
MAX_TOKENS=2048
TEMPERATURE=0.1
TOP_P=0.9
TOP_K=20
MIN_P=0
FLASH_ATTN=1
PRELOAD_MODEL=1
```

Optional:

```env
HF_TOKEN=your_huggingface_token
```

Request body:

```json
{
  "input": {
    "text": "这是一段需要翻译成自然英文的中文文本。",
    "source_lang": "zh",
    "target_lang": "en",
    "max_tokens": 512,
    "temperature": 0.1
  }
}
```

Response:

```json
{
  "translation": "This is a Chinese text that needs to be translated into natural English.",
  "model": "HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive",
  "model_file": "Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-Q4_K_P.gguf",
  "quant": "Q4_K_P"
}
```

## HTTP Pod Mode

For a normal GPU Pod, set:

```env
SERVICE_MODE=http
PORT=8000
```

Then call:

```bash
curl -X POST http://localhost:8000/translate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Qwen3.6-35B-A3B 很适合做高质量翻译服务。",
    "source_lang": "zh",
    "target_lang": "en"
  }'
```

Health check:

```text
GET /health
```

## Quant Guide

| Quant | Size | Suggested GPU | Notes |
| --- | ---: | --- | --- |
| `Q8_K_P` | 44 GB | A100/H100 80 GB | Highest quality |
| `Q6_K_P` | 31 GB | 64 GB+ preferred | Very high quality |
| `Q5_K_P` | 28 GB | 48 GB+ | Strong quality |
| `Q4_K_P` | 23 GB | 48 GB+ | Default, best balance |
| `Q4_K_M` | 21 GB | 48 GB+ | Slightly lighter |
| `IQ4_NL` | 20 GB | 24-48 GB | Lower memory option |

To use an exact file, override `MODEL_FILENAME`:

```env
MODEL_FILENAME=Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive-Q8_K_P.gguf
```

## Notes

- First boot downloads a large GGUF file from Hugging Face. Keep a network volume mounted so the cache survives restarts.
- This service is optimized for translation. It strips hidden thinking blocks if the model emits them.
- For long documents, split text into chunks at paragraph boundaries and send multiple requests.
