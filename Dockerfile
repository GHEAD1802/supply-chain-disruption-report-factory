FROM python:3.12-slim
WORKDIR /app
COPY . /app
ENV PYTHONPATH=/app/src
# Synthetic-data demo only; generates reports under /app/output
CMD ["python", "-m", "supply_chain_factory.cli", "--output-dir", "/app/output"]
