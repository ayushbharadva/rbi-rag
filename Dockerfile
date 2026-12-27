# The API image.
# Part 1 installs the packages and is thrown away afterwards.
FROM python:3.13-slim-trixie AS workshop
COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /srv
COPY pyproject.toml uv.lock ./
# Only the packages. This slow step runs again only when the package list changes.
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev --no-install-project

# Part 2 is what really runs.
FROM python:3.13-slim-trixie
WORKDIR /srv
ENV PATH="/srv/.venv/bin:$PATH" PYTHONUNBUFFERED=1
# A user without special rights, in case somebody breaks into the app.
RUN useradd --uid 1000 rag
COPY --from=workshop /srv/.venv .venv
COPY data data
COPY app app
USER rag
# Loading the rules takes a few seconds the first time and does nothing when they are already there.
CMD ["sh", "-c", "python -m app.ingest && exec uvicorn app.main:app --host 0.0.0.0 --port 8100"]
