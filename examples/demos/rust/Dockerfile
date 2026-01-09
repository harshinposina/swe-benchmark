FROM  rust:1.91.1-slim-bookworm
ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/cocoindex-io/cocoindex
WORKDIR /testbed
RUN chmod 777 /testbed
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        git \
        python3 \
        python3-dev && \
    rm -rf /var/lib/apt/lists/*
RUN git init && \
  git remote add origin ${SWEBENCH_REPO} && \
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
  git checkout FETCH_HEAD && \
  git remote remove origin
RUN cargo test --no-run
