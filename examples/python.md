# https://github.com/janeymunoz/crossword_generator.git

```Dockerfile
FROM astral/uv:0.9.10-python3.13-alpine

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/janeymunoz/crossword_generator.git
WORKDIR /testbed

RUN apk add --no-cache git

RUN uv venv --python 3.12
ENV PATH="/testbed/.venv/bin:${PATH}"

RUN uv pip install --no-cache-dir pillow==11.3.0 pytest==8.4.1 pytest-reportlog==0.3.0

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

printf "s\ntest\n" | python xword_generator.py
```

# https://github.com/pyecharts/pyecharts

```Dockerfile
FROM astral/uv:0.9.10-python3.13-alpine

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/pyecharts/pyecharts

WORKDIR /testbed
RUN chmod 777 /testbed

RUN apk add --no-cache git

RUN uv venv --python 3.9 && \
    uv pip install --no-cache-dir --no-deps \
    exceptiongroup==1.3.1 \
    iniconfig==2.1.0 \
    Jinja2==3.1.6 \
    MarkupSafe==3.0.3 \
    nose==1.3.7 \
    packaging==25.0 \
    pluggy==1.6.0 \
    prettytable==3.16.0 \
    Pygments==2.19.2 \
    pytest==8.4.2 \
    simplejson==3.20.2 \
    tomli==2.3.0 \
    typing_extensions==4.15.0 \
    wcwidth==0.2.14

RUN git init && \
  git remote add origin ${SWEBENCH_REPO} && \
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
  git checkout FETCH_HEAD && \
  git remote remove origin

RUN uv pip install -e /testbed --no-cache-dir --no-deps
```

```sh
#! /usr/bin/env sh
set -euxo pipefail

uv run -m pytest -v -raX
```