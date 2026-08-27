# Single multi-arch Dockerfile: builds for linux/amd64 (Render now) and linux/arm64
# (ECS/Graviton later) from the same source. Build with buildx for a target arch, e.g.
#   docker buildx build --platform linux/arm64 -t triviadle-backend .
#
# Base image defaults to AWS ECR Public's official-image mirror of `python:3.12-slim`:
# it dodges Docker Hub rate limits, aligns with the project's AWS/ECR posture, and works
# in networks where docker.io is blocked. Override with:
#   docker build --build-arg PYTHON_IMAGE=python:3.12-slim .
ARG PYTHON_IMAGE=public.ecr.aws/docker/library/python:3.12-slim
FROM ${PYTHON_IMAGE} AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# --- builder: install deps into a venv -------------------------------------
FROM base AS builder
WORKDIR /app
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"
COPY pyproject.toml ./
# Install runtime deps (resolve from pyproject) without building the app package yet.
RUN pip install --upgrade pip && \
    pip install \
      "fastapi>=0.110" "uvicorn[standard]>=0.29" "sqlalchemy>=2.0" "alembic>=1.13" \
      "psycopg2-binary>=2.9" "pydantic>=2.6" "pydantic-settings>=2.2" "PyJWT>=2.8" \
      "argon2-cffi>=23.1" "python-multipart>=0.0.9" "httpx>=0.27" \
      "email-validator>=2.0"

# --- runtime ---------------------------------------------------------------
FROM base AS runtime
WORKDIR /app
ENV PATH="/opt/venv/bin:$PATH"
COPY --from=builder /opt/venv /opt/venv

# Non-root user.
RUN useradd --create-home --uid 10001 appuser
COPY --chown=appuser:appuser . /app
RUN chmod +x /app/docker/entrypoint.sh

USER appuser
EXPOSE 8000
ENTRYPOINT ["/app/docker/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
