FROM python:3.12-slim
WORKDIR /app
# Dependencies first so this layer is reused when only source code changes
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY logparse ./logparse
CMD ["python", "-c", "import logparse; print('logparse ready')"]
