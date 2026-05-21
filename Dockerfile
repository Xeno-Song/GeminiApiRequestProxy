# 1. Build Stage
FROM python:3.13-slim AS builder

# uv 설치
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# 작업 디렉토리 설정
WORKDIR /app

# 의존성 파일 복사 및 설치 (캐싱 최적화)
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project

# 2. Runtime Stage
FROM python:3.13-slim

WORKDIR /app

# builder 단계에서 설치된 가상환경 복사
COPY --from=builder /app/.venv /app/.venv
# 소스 코드 복사
COPY app /app/app

# 환경 변수 설정
ENV PATH="/app/.venv/bin:$PATH"
ENV DOCKER_ENV=true
ENV PYTHONUNBUFFERED=1

# 포트 노출
EXPOSE 8000

# 서버 실행 (모듈 모드로 실행)
CMD ["python", "-m", "app.main"]
