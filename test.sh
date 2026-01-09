#! /usr/bin/env bash
set -euxo pipefail

if [ "$(id -u)" = "0" ]; then
    export HOME=/home/postgres
    exec su postgres -c "cd /testbed && HOME=/home/postgres bash /testbed/test.sh"
fi

cd /testbed

if [ ! -f "/testbed/.pg_version" ] || [ ! -f "/testbed/.pgrx_version" ]; then
    echo "ERROR: Version files not found"
    exit 1
fi

PG_VERSION=$(cat /testbed/.pg_version)
PGRX_VERSION=$(cat /testbed/.pgrx_version)

if [ -z "$PG_VERSION" ]; then
    echo "ERROR: PG_VERSION is empty"
    exit 1
fi

if [ -z "$PGRX_VERSION" ]; then
    echo "ERROR: PGRX_VERSION is empty"
    exit 1
fi

echo "Using PostgreSQL ${PG_VERSION} with pgrx ${PGRX_VERSION}"

PG_PORT=$((28800 + PG_VERSION))

export PG_CONFIG="/usr/lib/postgresql/${PG_VERSION}/bin/pg_config"
export PATH="/usr/lib/postgresql/${PG_VERSION}/bin:${PATH}"
export DATABASE_URL="postgresql://localhost:${PG_PORT}/postgres"

if [ -d "pg_search" ]; then
    PG_SEARCH_DIR="pg_search"
else
    PG_SEARCH_DIR="."
fi

cd ${PG_SEARCH_DIR}

PG_FEATURE="pg${PG_VERSION}"

if ! grep -q "\"${PG_FEATURE}\"" Cargo.toml && ! grep -q "${PG_FEATURE} = " Cargo.toml; then
    PG_FEATURE=$(grep -oP 'default = \["\K[^"]+' Cargo.toml | head -1)
    if [ -z "$PG_FEATURE" ]; then
        echo "WARNING: Could not detect feature, using pg${PG_VERSION}"
        PG_FEATURE="pg${PG_VERSION}"
    fi
fi

echo "Using PostgreSQL ${PG_VERSION} with feature '${PG_FEATURE}'"

trap 'set +e; cargo pgrx stop pg${PG_VERSION} 2>/dev/null; exit' EXIT

set +e
cargo pgrx stop pg${PG_VERSION} 2>/dev/null
set -e

cd /testbed/${PG_SEARCH_DIR}

export RUST_TEST_THREADS=1

if grep -q "default = \[\"pg" Cargo.toml; then
    cargo pgrx test pg${PG_VERSION} --no-default-features --features="${PG_FEATURE}"
else
    cargo pgrx test pg${PG_VERSION}
fi

cd /testbed

if [ -d "tests" ] && [ -f "tests/Cargo.toml" ]; then
    echo "Starting PostgreSQL for integration tests..."
    cd ${PG_SEARCH_DIR}
    cargo pgrx start pg${PG_VERSION}
    cd /testbed
    
    cargo test --package tests -- --test-threads=1 --skip replication
    
    echo "Stopping PostgreSQL..."
    cd ${PG_SEARCH_DIR}
    cargo pgrx stop pg${PG_VERSION}
    cd /testbed
fi

echo "All tests completed successfully!"
