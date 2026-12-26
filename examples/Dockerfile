FROM ghcr.io/dgtlmoon/changedetection.io:0.71.5

# Build from the repository root:
#   docker build -f examples/Dockerfile -t changedetection-camoucat .
COPY . /tmp/plugin
RUN python -m playwright install-deps firefox \
    && pip install --no-cache-dir "/tmp/plugin[geoip]" \
    && camoucat fetch \
    && rm -rf /tmp/plugin
