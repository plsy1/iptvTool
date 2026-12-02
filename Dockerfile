FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    IPTV_WEB_HOST=0.0.0.0 \
    IPTV_WEB_PORT=8000

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates ffmpeg tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN test ! -e /app/data/iptv.db \
    && mkdir -p /app/data /app/playlist /app/output

EXPOSE 8000
VOLUME ["/app/data", "/app/playlist"]

HEALTHCHECK --interval=1m --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import os, urllib.request; port = os.environ.get('IPTV_WEB_PORT', '8000'); urllib.request.urlopen(f'http://127.0.0.1:{port}/api/status', timeout=3)"]

CMD ["python", "main.py", "web"]
