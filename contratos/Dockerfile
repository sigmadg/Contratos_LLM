# Usamos una imagen base con Python 3.9 (puedes cambiar a 3.8/3.10 si prefieres)
FROM python:3.9-slim

# Instalamos dependencias del sistema (necesarias para algunas bibliotecas)
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Creamos y activamos un entorno virtual (opcional pero recomendado)
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Instalamos las bibliotecas con versiones compatibles
COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copiamos el código de la aplicación (opcional)
COPY . /app
WORKDIR /app

# Comando por defecto (puedes cambiarlo)
CMD ["python", "maint.py"]
