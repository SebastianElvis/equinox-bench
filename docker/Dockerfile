FROM eclipse-temurin:21-jre-jammy@sha256:d63bd8d9b171999cbed8576f2c76e874dd4856791a358536e5c4d407e77edc13 AS java

# One stage fetches the pinned JAR and every later stage copies it, so the
# build verifies the digest once and reaches the network once.
FROM python:3.12.11-slim-bookworm@sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7 AS tools
ARG TLAPLUS_VERSION=1.7.4
ARG TLAPLUS_SHA256=936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && mkdir -p /opt/tla \
    && curl -L --fail --silent --show-error \
       "https://github.com/tlaplus/tlaplus/releases/download/v${TLAPLUS_VERSION}/tla2tools.jar" \
       -o /opt/tla/tla2tools.jar \
    && echo "${TLAPLUS_SHA256}  /opt/tla/tla2tools.jar" | sha256sum --check - \
    && rm -rf /var/lib/apt/lists/*

# The evaluator reads a TLA+ module through SANY, so the image needs the
# compiled exporter. A JDK builds it here; the final image keeps only the JRE.
FROM eclipse-temurin:21-jdk-jammy AS shim
COPY --from=tools /opt/tla/tla2tools.jar /opt/tla/tla2tools.jar
COPY java/SanySemantics.java /tmp/java/SanySemantics.java
RUN mkdir -p /opt/tla/sany-shim \
    && javac -cp /opt/tla/tla2tools.jar -d /opt/tla/sany-shim /tmp/java/SanySemantics.java

FROM python:3.12.11-slim-bookworm@sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7

COPY --from=java /opt/java/openjdk /opt/java/openjdk
ENV PATH="/opt/java/openjdk/bin:${PATH}" \
    JAVA_HOME="/opt/java/openjdk" \
    TLAPLUS_JAR="/opt/tla/tla2tools.jar" \
    TLA_SANY_SHIM="/opt/tla/sany-shim" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY --from=tools /opt/tla/tla2tools.jar /opt/tla/tla2tools.jar
COPY --from=shim /opt/tla/sany-shim /opt/tla/sany-shim

WORKDIR /bench
# The repository installs every Python dependency with uv. The image uses the
# same installer, from a pinned uv release. The build then removes uv, because
# the evaluator runs untrusted submissions and needs no installer.
COPY --from=ghcr.io/astral-sh/uv:0.10.7@sha256:edd1fd89f3e5b005814cc8f777610445d7b7e3ed05361f9ddfae67bebfe8456a /uv /usr/local/bin/uv
COPY pyproject.toml README.md ./
COPY src ./src
# The install reads no index. `scripts/fetch-wheels` writes the wheelhouse
# first, and it pins every wheel by the hash in `uv.lock`. The build therefore
# needs no network here, and it cannot pick up a package that the lock file
# does not name.
RUN --mount=type=bind,from=wheels,target=/wheels \
    uv pip install --system --no-cache --offline --no-index \
    --find-links /wheels . \
    && rm /usr/local/bin/uv

RUN useradd --create-home --uid 10001 evaluator \
    && mkdir -p /workspace \
    && chown evaluator:evaluator /workspace
USER evaluator
ENTRYPOINT ["tlabench"]
