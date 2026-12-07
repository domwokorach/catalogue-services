FROM python:3.13-slim
WORKDIR /app
COPY cats/ cats/
COPY static/ static/
ENV HOST=0.0.0.0 PORT=8000 LOG_LEVEL=INFO PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin cats
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["python", "-m", "cats.server"]
