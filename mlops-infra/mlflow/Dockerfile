FROM python:3.8-slim

# Install system dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Install Python packages
RUN pip install --no-cache-dir \
    mlflow==2.17.2 \
    boto3==1.34.0 \
    pymysql==1.1.0 \
    psycopg2-binary==2.9.9 \
    SQLAlchemy==2.0.23

# Create working directory
WORKDIR /mlflow

# Expose MLflow port
EXPOSE 5000

# Default command will be overridden in docker-compose
CMD ["mlflow", "server", "--host", "0.0.0.0"]
