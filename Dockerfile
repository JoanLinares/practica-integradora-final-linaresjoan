ARG APP_PYTHON_IMAGE=python:3.13-slim-bookworm
ARG AIRFLOW_BASE_IMAGE=apache/airflow:2.10.5-python3.12

FROM ${APP_PYTHON_IMAGE} AS app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml enunciado.md app.py ./

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64

RUN pip install --upgrade pip setuptools wheel \
    && pip install .

COPY src ./src
COPY ml ./ml
COPY config ./config

EXPOSE 5000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=5)"

CMD ["python", "app.py"]

FROM ${AIRFLOW_BASE_IMAGE} AS airflow

USER root

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/opt/airflow/project

USER airflow

WORKDIR /opt/airflow/project

# Airflow runs on its official Python image, so the pipeline dependencies are
# installed directly instead of installing the project metadata that targets 3.13.
RUN pip install --no-cache-dir \
    "python-dotenv>=1.0.1,<2.0.0" \
    "pandas>=2.2.3,<3.0.0" \
    "numpy>=2.2.0,<3.0.0" \
    "scikit-learn>=1.6.0,<2.0.0" \
    "matplotlib>=3.9.0,<4.0.0" \
    "seaborn>=0.13.2,<1.0.0" \
    "psycopg2-binary>=2.9.9,<3.0.0" \
    "pymongo>=4.7.2,<5.0.0" \
    "pyspark>=3.5.1,<4.0.0" \
    "Pillow>=11.0.0,<12.0.0" \
    "opencv-python-headless>=4.10.0.84,<5.0.0" \
    "PyYAML>=6.0.1,<7.0.0" \
    "pydantic>=2.7.1,<3.0.0" \
    "requests>=2.32.0,<3.0.0" \
    "tensorflow>=2.20.0,<3.0.0"

COPY --chown=airflow:0 pyproject.toml enunciado.md app.py ./
COPY --chown=airflow:0 src ./src
COPY --chown=airflow:0 ml ./ml
COPY --chown=airflow:0 config ./config

FROM app AS final
