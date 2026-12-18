FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python

WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends gcc libc6-dev && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN gcc -O3 -shared -fPIC $(python3-config --includes) _udp_fast.c -lm -o _udp_fast$(python3-config --extension-suffix) && \
    apt-get purge -y --auto-remove gcc libc6-dev

EXPOSE 25573

CMD ["python3", "app.py"]
