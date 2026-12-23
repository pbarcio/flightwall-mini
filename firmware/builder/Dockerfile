FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git g++ make && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "platformio==6.1.*" "esptool>=5,<6" Pillow
ENV PLATFORMIO_CORE_DIR=/pio PLATFORMIO_SETTING_ENABLE_TELEMETRY=no
WORKDIR /fw
