FROM astral/uv:0.9.10-python3.13-alpine

COPY . .
RUN uv sync --no-dev --locked
ENTRYPOINT ["uv", "run", "enval-cli"]
