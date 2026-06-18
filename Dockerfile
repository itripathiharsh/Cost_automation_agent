# Production Dockerfile for Repository Governance Framework
FROM python:3.11-slim

WORKDIR /app

# Install build dependencies if any
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy packaging and source files
COPY pyproject.toml README.md ./
COPY src/ ./src/

# Install the framework
RUN pip install --no-cache-dir .

# Clean up build artifacts
RUN apt-get purge -y --auto-remove build-essential

# Default command and entrypoint
ENTRYPOINT ["framework"]
CMD ["--help"]
