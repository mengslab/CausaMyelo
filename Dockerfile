FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /opt/causamyelo
COPY . /opt/causamyelo
RUN python -m pip install --no-cache-dir --upgrade pip && python -m pip install --no-cache-dir -e ".[app]"
EXPOSE 8765
CMD ["python","scripts/run_app.py","--host","0.0.0.0","--port","8765","--no-browser"]
