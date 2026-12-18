# ---------- Étape 1 : build (installation des dépendances) ----------
FROM python:3.13-slim AS build

WORKDIR /src
# On copie d'abord requirements.txt seul : tant qu'il ne change pas,
# Docker réutilise la couche en cache et ne réinstalle rien.
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- Étape 2 : image finale ----------
FROM python:3.13-slim

ARG APP_VERSION=0.1.0
ENV APP_VERSION=${APP_VERSION} \
    VINCITASKS_DB=/tmp/vincitasks.db \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Correctifs de sécurité des paquets système (openssl, libc...), puis utilisateur non root
RUN apt-get update \
    && apt-get upgrade -y --no-install-recommends \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app

# On ne récupère que le résultat de l'étape build
COPY --from=build /install /usr/local

WORKDIR /app
COPY app/ app/
COPY wsgi.py .

USER 10001
EXPOSE 8000

# python:3.12-slim n'a pas curl : on interroge /health avec Python
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2).status == 200 else 1)"

CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]
