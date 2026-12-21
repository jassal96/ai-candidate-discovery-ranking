FROM python:3.12-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
COPY . .
RUN --mount=type=secret,id=ca_bundle,target=/run/secrets/ca_bundle \
    if [ -f /run/secrets/ca_bundle ]; then export PIP_CERT=/run/secrets/ca_bundle; fi && \
    python -m pip install --no-cache-dir -r requirements-demo.txt && useradd --create-home reviewer && chmod -R a+rX /app
USER reviewer
EXPOSE 8501
HEALTHCHECK --interval=15s --timeout=3s --start-period=15s --retries=3 CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health',timeout=2)"]
CMD ["streamlit","run","app.py","--server.address=0.0.0.0","--server.headless=true"]
