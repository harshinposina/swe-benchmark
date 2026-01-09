FROM node:4.8.4-alpine

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/Mango/slideout
WORKDIR /testbed

RUN apk add --no-cache git python build-base

RUN chmod 777 /testbed

RUN npm install \
  decouple@0.0.1 \
  better-assert@1.0.1 \
  jsdom@3.1.1 \
  browserify@7.0.3 \
  jshint@2.6.3 \
  uglify-js@2.4.15 \
  mocha@2.1.0

RUN npm install git+https://github.com/Mango/emitter.git#41ab8a3956269c7ed468bde50203e15b3274152f

RUN git init && \
  git remote add origin ${SWEBENCH_REPO} && \
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
  git checkout FETCH_HEAD && \
  git remote remove origin

RUN npm run build
