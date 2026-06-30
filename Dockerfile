FROM nvidia/cuda:12.4.1-runtime-ubuntu22.04

ARG LLAMA_CPP_PYTHON_VERSION=0.3.32

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/runpod-volume/hf-cache \
    MODEL_REPO=HauhauCS/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive \
    MODEL_BASENAME=Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive \
    MODEL_QUANT=Q4_K_P \
    SERVICE_MODE=serverless \
    N_GPU_LAYERS=-1 \
    N_CTX=32768 \
    N_BATCH=1024 \
    N_THREADS=8 \
    FLASH_ATTN=1 \
    MAX_TOKENS=2048 \
    TEMPERATURE=0.1 \
    TOP_P=0.9 \
    TOP_K=20 \
    MIN_P=0 \
    PRELOAD_MODEL=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        git \
        libgomp1 \
        python3 \
        python3-pip \
        python3-venv \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s /usr/bin/python3 /usr/local/bin/python

WORKDIR /app

COPY requirements.txt .

RUN python3 -m pip install --upgrade pip setuptools wheel \
    && python3 -m pip install \
        --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu124 \
        "llama-cpp-python==${LLAMA_CPP_PYTHON_VERSION}" \
    && python3 -m pip install -r requirements.txt

COPY app ./app
COPY start.sh ./start.sh

RUN chmod +x ./start.sh \
    && mkdir -p /runpod-volume/hf-cache

EXPOSE 8000

CMD ["./start.sh"]
