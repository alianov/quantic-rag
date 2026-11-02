FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --uid 10001 --create-home app
COPY quantic ./quantic
COPY static ./static
COPY corpus ./corpus
COPY mock_data ./mock_data
COPY migrations ./migrations
COPY evaluation ./evaluation
USER 10001:10001
EXPOSE 8041
CMD ["uvicorn", "quantic.web:app", "--host", "0.0.0.0", "--port", "8041", "--workers", "1"]
