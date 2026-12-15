# syntax=docker/dockerfile:1
ARG PYTHON_IMAGE=python:3.12-slim-bookworm
FROM ${PYTHON_IMAGE} AS builder
WORKDIR /build
COPY pyproject.toml README.md LICENSE ./
COPY src/ src/
COPY release/requirements-py312-linux.txt /tmp/constraints.txt
RUN python -m pip wheel --no-cache-dir --constraint /tmp/constraints.txt \
    --wheel-dir /wheels .

FROM ${PYTHON_IMAGE} AS runtime
LABEL org.opencontainers.image.title="RAPN" \
      org.opencontainers.image.description="Resource-Aware Petri Nets: headless execution and Monte Carlo analysis" \
      org.opencontainers.image.authors="Maksym Figat" \
      org.opencontainers.image.version="0.2.0"
COPY --from=builder /wheels /wheels
RUN python -m pip install --no-cache-dir --no-index /wheels/*.whl \
    && rm -rf /wheels \
    && useradd --uid 10001 --create-home rapn \
    && mkdir /work && chown rapn:rapn /work
COPY examples/ /opt/rapn/examples/
COPY CITATION.cff CITATION.bib LICENSE /opt/rapn/
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/tmp
USER 10001:10001
WORKDIR /work
CMD ["rapn", "--help"]
