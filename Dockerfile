FROM rust:1.85-slim AS tinyasr-build
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git clone https://github.com/dkaraush/tinyasr.git .
RUN git checkout c2e03f26442ab2e4b9e14c3919a85eede2f86d84 \
    && sed -i 's/crate-type = ["rlib", "staticlib"]/crate-type = ["rlib", "staticlib", "cdylib"]/' Cargo.toml \
    && cargo build --release --features c-api

FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg unixodbc unixodbc-dev libgomp1 && rm -rf /var/lib/apt/lists/*
COPY --from=tinyasr-build /src/target/release/libtinyasr.so /usr/local/lib/libtinyasr.so
RUN ldconfig
WORKDIR /app
COPY pyproject.toml README.md ./
COPY app ./app
RUN pip install .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
