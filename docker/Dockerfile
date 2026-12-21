FROM eclipse-temurin:21-jre-jammy@sha256:d63bd8d9b171999cbed8576f2c76e874dd4856791a358536e5c4d407e77edc13 AS java

# This stage fetches the exact JAR. The checksum makes the remote file part of
# the build contract. No package index can change this stage.
FROM scratch AS tools
ADD --chmod=0644 \
    --checksum=sha256:936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88 \
    https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar \
    /opt/tla/tla2tools.jar

# The evaluator reads a TLA+ module through SANY and replaces some TLC operators,
# so the image needs the compiled Java classes. A JDK builds them here; the final
# image keeps only the JRE.
FROM eclipse-temurin:21-jdk-jammy@sha256:55fb9bf738f5d9b4a6c01b39337e3070d3e27370dd3c478fd1d5d3cd2233c6d8 AS shim
COPY --from=tools /opt/tla/tla2tools.jar /opt/tla/tla2tools.jar
COPY src/tla_toolkit/java /tmp/java
RUN mkdir -p /opt/tla/sany-shim \
    && javac -cp /opt/tla/tla2tools.jar -d /opt/tla/sany-shim \
        $(find /tmp/java -name "*.java")

# Build one project wheel from the locked build dependencies. The final image
# does not contain these build dependencies.
FROM python:3.12.11-slim-bookworm@sha256:519591d6871b7bc437060736b9f7456b8731f1499a57e22e6c285135ae657bf7 AS package
COPY --from=ghcr.io/astral-sh/uv:0.10.7@sha256:edd1fd89f3e5b005814cc8f777610445d7b7e3ed05361f9ddfae67bebfe8456a /uv /usr/local/bin/uv
WORKDIR /build
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN --mount=type=bind,from=wheels,target=/wheels \
    uv export --locked --only-group evaluator-build \
      --format requirements-txt --output-file /tmp/build.txt \
    && uv pip install --system --no-cache --offline --no-index \
      --find-links /wheels --require-hashes --requirements /tmp/build.txt \
    && uv build --wheel --offline --no-build-isolation --out-dir /dist . \
    && uv export --locked --no-default-groups --no-emit-project \
      --format requirements-txt --output-file /dist/runtime.txt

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
# The image installs the locked runtime dependencies and the wheel that the
# package stage built. It removes uv before it runs an untrusted submission.
COPY --from=ghcr.io/astral-sh/uv:0.10.7@sha256:edd1fd89f3e5b005814cc8f777610445d7b7e3ed05361f9ddfae67bebfe8456a /uv /usr/local/bin/uv
COPY --from=package /dist /dist
RUN --mount=type=bind,from=wheels,target=/wheels \
    uv pip install --system --no-cache --offline --no-index \
      --find-links /wheels --require-hashes --requirements /dist/runtime.txt \
    && uv pip install --system --no-cache --offline --no-index \
      --no-deps /dist/tla_agent_bench-*.whl \
    && rm /usr/local/bin/uv \
    && rm -rf /dist

RUN useradd --create-home --uid 10001 evaluator \
    && mkdir -p /workspace \
    && chown evaluator:evaluator /workspace
USER evaluator
ENTRYPOINT ["tlabench"]
