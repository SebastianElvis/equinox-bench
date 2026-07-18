FROM eclipse-temurin:21-jre-jammy@sha256:d63bd8d9b171999cbed8576f2c76e874dd4856791a358536e5c4d407e77edc13 AS java

FROM python:3.12.11-slim-bookworm@sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7

ARG TLAPLUS_VERSION=1.7.4
ARG TLAPLUS_SHA256=936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88

COPY --from=java /opt/java/openjdk /opt/java/openjdk
ENV PATH="/opt/java/openjdk/bin:${PATH}" \
    JAVA_HOME="/opt/java/openjdk" \
    TLAPLUS_JAR="/opt/tla/tla2tools.jar" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && mkdir -p /opt/tla \
    && curl -L --fail --silent --show-error \
       "https://github.com/tlaplus/tlaplus/releases/download/v${TLAPLUS_VERSION}/tla2tools.jar" \
       -o "${TLAPLUS_JAR}" \
    && echo "${TLAPLUS_SHA256}  ${TLAPLUS_JAR}" | sha256sum --check - \
    && apt-get purge -y curl \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /bench
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .

RUN useradd --create-home --uid 10001 evaluator \
    && mkdir -p /workspace \
    && chown evaluator:evaluator /workspace
USER evaluator
ENTRYPOINT ["tlabench"]
