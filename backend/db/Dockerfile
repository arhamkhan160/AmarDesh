FROM postgres:15

# postgis (apt) + pgvector (built from source) — the two extensions the
# spec requires beyond stock Postgres (§4): jurisdiction polygons and
# duplicate-issue embeddings.
RUN apt-get update && apt-get install -y --no-install-recommends \
      postgresql-15-postgis-3 \
      postgresql-15-postgis-3-scripts \
      build-essential \
      postgresql-server-dev-15 \
      git \
      ca-certificates \
    && git clone --branch v0.7.4 --depth 1 https://github.com/pgvector/pgvector.git /tmp/pgvector \
    && cd /tmp/pgvector && make && make install \
    && rm -rf /tmp/pgvector \
    && apt-get purge -y --auto-remove build-essential postgresql-server-dev-15 git \
    && rm -rf /var/lib/apt/lists/*
