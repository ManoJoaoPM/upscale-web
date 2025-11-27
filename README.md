# 🖼️ Upscale Web – RealESRGAN (Flask + Docker)

Uma aplicação web simples para enviar imagens e gerar versões em alta resolução (2x ou 4x) usando RealESRGAN.

## 🚀 Funcionalidades
- Upload de imagem
- Escolha entre upscale 2x ou 4x
- Visualizar e baixar resultado
- Front-end simples e elegante
- Uso via Docker (ideal para EasyPanel, Dokku, VPS etc.)

## 📦 Como rodar localmente

```bash
docker build -t upscale-web .
docker run -p 8000:8000 upscale-web
