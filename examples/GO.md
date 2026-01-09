# https://github.com/navidrome/navidrome.git

```Dockerfile
FROM golang:1.24.10-alpine3.22

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/navidrome/navidrome.git

RUN apk update && \
  apk add --no-cache git make nodejs npm taglib-dev sqlite-dev g++ zlib-dev

RUN npm install -g vite@7.2.4

WORKDIR /testbed
RUN chmod 777 /testbed

RUN git init && \
  git remote add origin ${SWEBENCH_REPO} && \
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
  git checkout FETCH_HEAD && \
  git remote remove origin
```

```sh
#! /usr/bin/env sh
set -euxo pipefail

make setup && make build

go test -tags=netgo ./model -ginkgo.skip='IsAudioFile' -v
```