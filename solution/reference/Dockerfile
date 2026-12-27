# Gearworks — container image (optional path; the measured path on the build host is native)
FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir pytest==9.2.0 playwright==1.66.1 && python -m playwright install --with-deps chromium
COPY . /app
EXPOSE 15615
CMD ["python", "scripts/serve.py", "--port", "15615", "--root", "/app"]
