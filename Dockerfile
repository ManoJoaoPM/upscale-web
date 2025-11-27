FROM python:3.10-slim

ENV DEBIAN_FRONTEND=noninteractive

# Instala dependências do sistema (AGORA INCLUINDO libgl1)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ make \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libgl1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Rodar com gunicorn em produção (muito melhor que flask run)
CMD ["python", "app.py"]

