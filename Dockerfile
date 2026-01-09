FROM rust:1.82.0-slim-bookworm

ENV SWEBENCH_REPO=https://github.com/paradedb/paradedb

WORKDIR /testbed
RUN chmod 777 /testbed

SHELL ["/bin/bash", "-o", "pipefail", "-c"]

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        git \
        build-essential \
        ca-certificates \
        wget \
        curl \
        gnupg \
        lsb-release \
        pkg-config \
        clang \
        libclang-dev \
        libssl-dev \
        lsof && \
    rm -rf /var/lib/apt/lists/*

RUN useradd -m -s /bin/bash postgres

RUN wget --quiet -O - https://www.postgresql.org/media/keys/ACCC4CF8.asc | \
    gpg --dearmor -o /etc/apt/trusted.gpg.d/postgresql.gpg && \
    sh -c 'echo "deb http://apt.postgresql.org/pub/repos/apt/ $(lsb_release -cs)-pgdg main" > /etc/apt/sources.list.d/pgdg.list' && \
    apt-get update && \
    rm -rf /var/lib/apt/lists/*

ARG SWEBENCH_COMMIT_HASH

RUN git init && \
    git remote add origin ${SWEBENCH_REPO} && \
    git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
    git checkout FETCH_HEAD && \
    git remote remove origin

RUN if [ -f "pg_search/Cargo.toml" ]; then \
        CARGO_FILE="pg_search/Cargo.toml"; \
    elif [ -f "Cargo.toml" ]; then \
        CARGO_FILE="Cargo.toml"; \
    else \
        echo "ERROR: Cannot find Cargo.toml"; \
        exit 1; \
    fi && \
    DEFAULT_LINE=$(grep -E '^\s*default\s*=\s*\[' "$CARGO_FILE" | head -1) && \
    if echo "$DEFAULT_LINE" | grep -q 'pg17'; then \
        PG_VERSION=17; \
    elif echo "$DEFAULT_LINE" | grep -q 'pg16'; then \
        PG_VERSION=16; \
    elif echo "$DEFAULT_LINE" | grep -q 'pg15'; then \
        PG_VERSION=15; \
    elif echo "$DEFAULT_LINE" | grep -q 'pg14'; then \
        PG_VERSION=14; \
    else \
        echo "WARNING: Could not detect PG version from default feature, using 17"; \
        PG_VERSION=17; \
    fi && \
    echo "$PG_VERSION" > /testbed/.pg_version && \
    echo "Detected PostgreSQL version: $PG_VERSION"

RUN PG_VERSION=$(cat /testbed/.pg_version) && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
        "postgresql-${PG_VERSION}" \
        "postgresql-server-dev-${PG_VERSION}" && \
    rm -rf /var/lib/apt/lists/* && \
    echo "Installed PostgreSQL ${PG_VERSION}"

RUN PG_VERSION=$(cat /testbed/.pg_version) && \
    export PG_CONFIG="/usr/lib/postgresql/${PG_VERSION}/bin/pg_config" && \
    export PATH="/usr/lib/postgresql/${PG_VERSION}/bin:${PATH}" && \
    if [ -f "Cargo.toml" ] && grep -q "\[workspace.dependencies\]" Cargo.toml; then \
        PGRX_VERSION=$(grep -A 20 "\[workspace.dependencies\]" Cargo.toml | \
            grep -E "^\s*pgrx\s*=" | head -1 | \
            grep -oP '"=?\K[0-9.]+(?=")' | head -1); \
    elif [ -f "pg_search/Cargo.toml" ]; then \
        PGRX_VERSION=$(grep -E "^\s*pgrx\s*=" pg_search/Cargo.toml | head -1 | \
            grep -oP '"=?\K[0-9.]+(?=")' | head -1); \
    fi && \
    if [ -z "$PGRX_VERSION" ]; then \
        echo "pgrx not found in Cargo.toml, checking Cargo.lock..."; \
        if [ -f "Cargo.lock" ]; then \
            PGRX_VERSION=$(grep -A 2 '^name = "cargo-pgrx"' Cargo.lock | grep '^version = ' | head -1 | grep -oP '"\K[0-9.]+(?=")'); \
        fi; \
        if [ -z "$PGRX_VERSION" ] && [ -f "Cargo.lock" ]; then \
            PGRX_VERSION=$(grep -A 2 '^name = "pgrx"' Cargo.lock | grep '^version = ' | head -1 | grep -oP '"\K[0-9.]+(?=")'); \
        fi; \
    fi && \
    if [ -z "$PGRX_VERSION" ]; then \
        echo "ERROR: Could not detect pgrx version from Cargo.toml or Cargo.lock"; \
        echo "=== Checking Cargo.toml ==="; \
        if [ -f "Cargo.toml" ]; then \
            grep -i pgrx Cargo.toml || echo "No pgrx found in Cargo.toml"; \
        fi; \
        echo "=== Checking pg_search/Cargo.toml ==="; \
        if [ -f "pg_search/Cargo.toml" ]; then \
            grep -i pgrx pg_search/Cargo.toml || echo "No pgrx found in pg_search/Cargo.toml"; \
        fi; \
        echo "=== Checking Cargo.lock ==="; \
        if [ -f "Cargo.lock" ]; then \
            grep -A 2 'name = ".*pgrx' Cargo.lock | head -10 || echo "No pgrx found in Cargo.lock"; \
        fi; \
        exit 1; \
    fi && \
    echo "$PGRX_VERSION" > /testbed/.pgrx_version && \
    echo "Detected pgrx version: $PGRX_VERSION" && \
    cargo install --locked cargo-pgrx --version "$PGRX_VERSION" --root /usr/local && \
    rm -rf ~/.cargo/registry/cache ~/.cargo/git/checkouts

RUN if grep -rq "pgvector" . --include="*.toml" --include="*.rs" 2>/dev/null; then \
        PG_VERSION=$(cat /testbed/.pg_version) && \
        if [ "$PG_VERSION" -le 16 ]; then \
            PGVECTOR_VERSION="0.7.4"; \
        else \
            PGVECTOR_VERSION="0.8.0"; \
        fi && \
        echo "Installing pgvector ${PGVECTOR_VERSION} for PostgreSQL ${PG_VERSION}" && \
        cd /tmp && \
        git init pgvector && \
        cd pgvector && \
        git remote add origin https://github.com/pgvector/pgvector.git && \
        git fetch --depth 1 origin "v${PGVECTOR_VERSION}" && \
        git checkout FETCH_HEAD && \
        PG_CONFIG="/usr/lib/postgresql/${PG_VERSION}/bin/pg_config" make -j"$(nproc)" && \
        make install && \
        cd / && \
        rm -rf /tmp/pgvector; \
    else \
        echo "Skipping pgvector (not referenced in source)"; \
    fi

RUN PG_VERSION=$(cat /testbed/.pg_version) && \
    mkdir -p /var/run/postgresql /usr/local/cargo && \
    chown -R postgres:postgres /var/run/postgresql && \
    chmod 777 /var/run/postgresql && \
    chown -R postgres:postgres /testbed && \
    chown -R postgres:postgres /usr/local/cargo && \
    chown -R postgres:postgres "/usr/share/postgresql/${PG_VERSION}/extension" && \
    chown -R postgres:postgres "/usr/lib/postgresql/${PG_VERSION}/lib"

USER postgres
ENV HOME=/home/postgres

RUN PG_VERSION=$(cat /testbed/.pg_version) && \
    PGRX_VERSION=$(cat /testbed/.pgrx_version) && \
    export PG_CONFIG=/usr/lib/postgresql/${PG_VERSION}/bin/pg_config && \
    export PATH=/usr/lib/postgresql/${PG_VERSION}/bin:$PATH && \
    echo "Initializing pgrx as postgres user for PG${PG_VERSION}" && \
    cargo pgrx init "--pg${PG_VERSION}=$PG_CONFIG" && \
    if grep -q "pg${PG_VERSION}" pg_search/Cargo.toml 2>/dev/null; then \
        echo "Pre-compiling tests with pg${PG_VERSION} feature"; \
        if ! cargo test --no-run --features="pg${PG_VERSION}" --no-default-features; then \
            cargo test --no-run; \
        fi; \
    else \
        echo "Pre-compiling tests with default features"; \
        cargo test --no-run; \
    fi

USER root
