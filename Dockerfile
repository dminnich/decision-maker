FROM python:3.13-slim
WORKDIR /app

COPY pyproject.toml .
RUN pip install --no-cache-dir .

COPY . .
RUN chmod +x /app/entrypoint.sh

RUN groupadd -g 2022 dmuser && useradd -u 2022 -g 2022 -s /bin/bash dmuser
USER 2022

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
