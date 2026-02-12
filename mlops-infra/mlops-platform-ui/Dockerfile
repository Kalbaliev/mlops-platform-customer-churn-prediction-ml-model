FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 3002

CMD ["streamlit", "run", "app.py", "--server.port=3002", "--server.address=0.0.0.0"]
