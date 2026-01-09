FROM astral/uv:0.9.10-python3.13-alpine

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/tweepy/tweepy

WORKDIR /testbed
RUN chmod 777 /testbed

RUN apk add --no-cache git

RUN git init && \
  git remote add origin ${SWEBENCH_REPO} && \
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
  git checkout FETCH_HEAD && \
  git remote remove origin

RUN uv venv --python 3.13 .venv
ENV PATH="/testbed/.venv/bin:${PATH}"
RUN uv pip install --no-cache-dir --no-deps \
  aiohappyeyeballs==2.6.1 \
  aiohttp==3.13.2 \
  aiosignal==1.4.0 \
  async-lru==2.0.5 \
  attrs==25.4.0 \
  cachetools==6.2.2 \
  certifi==2025.11.12 \
  chardet==5.2.0 \
  charset-normalizer==3.4.4 \
  colorama==0.4.6 \
  coverage==7.12.0 \
  coveralls==4.0.2 \
  distlib==0.4.0 \
  docopt==0.6.2 \
  filelock==3.20.0 \
  frozenlist==1.8.0 \
  idna==3.11 \
  iniconfig==2.3.0 \
  multidict==6.7.0 \
  oauthlib==3.3.1 \
  packaging==25.0 \
  platformdirs==4.5.0 \
  pluggy==1.6.0 \
  propcache==0.4.1 \
  Pygments==2.19.2 \
  pyproject-api==1.10.0 \
  pytest==8.4.1 \
  pytest-reportlog==0.3.0 \
  PyYAML==6.0.3 \
  requests==2.32.5 \
  requests-oauthlib==2.0.0 \
  tox==4.32.0 \
  urllib3==1.26.20 \
  vcrpy==7.0.0 \
  virtualenv==20.35.4 \
  wrapt==2.0.1 \
  yarl==1.22.0

RUN uv pip install -e /testbed --no-cache-dir --no-deps
