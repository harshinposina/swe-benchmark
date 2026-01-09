FROM eclipse-temurin:17.0.17_10-jdk-alpine-3.22

ARG SWEBENCH_COMMIT_HASH
ENV SWEBENCH_REPO=https://github.com/baomidou/dynamic-datasource

WORKDIR /testbed
RUN chmod 777 /testbed

RUN apk add --no-cache git

RUN git init && \
  git remote add origin ${SWEBENCH_REPO} && \
  git fetch --depth 1 origin ${SWEBENCH_COMMIT_HASH} && \
  git checkout FETCH_HEAD && \
  git remote remove origin

RUN ./mvnw clean install -DskipTests