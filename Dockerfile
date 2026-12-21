ARG ODOO_VERSION=20.0
FROM odoo:${ODOO_VERSION}

USER root

RUN apt-get update && \
    DEBIAN_FRONTEND=noninteractive \
    apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

RUN pip3 install --no-cache-dir --break-system-packages \
    packaging \
    "paramiko<4.0.0" \
    pysftp \
    cryptography

USER odoo