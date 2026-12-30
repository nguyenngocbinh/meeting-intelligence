FROM rust:1.89-slim AS tinyasr-build
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates build-essential && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git clone --filter=blob:none --no-checkout https://github.com/dkaraush/tinyasr.git . \
    && git sparse-checkout init --cone \
    && git sparse-checkout set src include \
    && git fetch origin c2e03f26442ab2e4b9e14c3919a85eede2f86d84 \
    && git checkout --detach c2e03f26442ab2e4b9e14c3919a85eede2f86d84 \
    && sed -i 's/"staticlib"/"staticlib", "cdylib"/' Cargo.toml \
    && cargo build --release --features c-api

FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl gnupg apt-transport-https ffmpeg unixodbc unixodbc-dev libgomp1 \
    && mkdir -p /usr/share/keyrings \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && echo "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft-prod.gpg] https://packages.microsoft.com/debian/12/prod bookworm main" > /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=tinyasr-build /src/target/release/libtinyasr.so /usr/local/lib/libtinyasr.so
RUN ldconfig
WORKDIR /app
COPY pyproject.toml README.md alembic.ini ./
COPY app ./app
COPY migrations ./migrations
RUN pip install .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
