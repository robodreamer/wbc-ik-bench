FROM python:3.12-slim

WORKDIR /bench
COPY . /bench

RUN apt-get update && apt-get install -y --no-install-recommends git build-essential \
    && rm -rf /var/lib/apt/lists/* \
    && pip install -U pip \
    && pip install -e ".[dev,judge,report]" \
    && pip install -r envs/cpu/requirements.txt \
    && pip install "jax==0.6.2" "jaxlib==0.6.2" jaxlie yourdfpy jaxtyping \
    && pip install "jaxls @ git+https://github.com/brentyi/jaxls.git@50a58be88c5ef74532f09e3f55268b4f02c490e3" \
    && pip install --no-deps "pyroki @ git+https://github.com/chungmin99/pyroki.git@388e43e1fc0d0ee382968d3dd72970fd62a0450c" \
    && python scripts/fetch_robots.py

ENV OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
CMD ["wbc-ik-bench", "run", "--suite", "mvp"]
