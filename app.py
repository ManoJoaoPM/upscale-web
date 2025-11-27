import os
import io
import uuid
import time
import warnings
warnings.filterwarnings('ignore')

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash
)

import torch
import numpy as np
from PIL import Image
from basicsr.archs.rrdbnet_arch import RRDBNet
from realesrgan import RealESRGANer

# ============================
# CONFIGURAÇÕES
# ============================

MODEL_PATH = os.getenv("REALESRGAN_MODEL_PATH", "RealESRGAN_x4plus.pth")
DEFAULT_OUTSCALE = 4.0  # valor padrão se nada for escolhido
MAX_INPUT_SIDE = int(os.getenv("MAX_INPUT_SIDE", "800"))  # limita tamanho da imagem de entrada
MAX_CONTENT_LENGTH_MB = 10

# Força CPU (se tiver GPU e quiser usar, dá pra adaptar)
DEVICE = "cpu"

# ============================
# INICIALIZAÇÃO DO MODELO
# ============================

print(f"Carregando modelo em {DEVICE}...")

state_dict = torch.load(MODEL_PATH, map_location=DEVICE)['params_ema']

model = RRDBNet(
    num_in_ch=3,
    num_out_ch=3,
    num_feat=64,
    num_block=23,
    num_grow_ch=32,
    scale=4
)
model.load_state_dict(state_dict, strict=True)
model.to(DEVICE)

upsampler = RealESRGANer(
    scale=4,
    model_path=MODEL_PATH,
    model=model,
    tile=0,        # em CPU, 0 costuma ser mais simples; se ficar pesado, podemos testar tiles
    pre_pad=0,
    half=False,
    device=DEVICE
)

print("Modelo carregado com sucesso.")

# ============================
# FLASK APP
# ============================

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "troque-esta-chave")
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH_MB * 1024 * 1024

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
RESULT_FOLDER = os.path.join(BASE_DIR, "static", "results")
os.makedirs(RESULT_FOLDER, exist_ok=True)


def resize_if_needed(img: Image.Image) -> Image.Image:
    """Redimensiona a imagem se o maior lado for maior que MAX_INPUT_SIDE."""
    w, h = img.size
    max_side = max(w, h)
    if max_side <= MAX_INPUT_SIDE:
        return img

    scale = MAX_INPUT_SIDE / max_side
    new_size = (int(w * scale), int(h * scale))
    print(f"[resize] {w}x{h} -> {new_size[0]}x{new_size[1]}")
    return img.resize(new_size, Image.LANCZOS)


def upscale_pil_image(pil_img: Image.Image, outscale: float) -> Image.Image:
    """Aplica o upscale usando RealESRGAN e retorna uma nova PIL.Image."""
    img_np = np.array(pil_img.convert("RGB"))
    output, _ = upsampler.enhance(img_np, outscale=outscale)
    return Image.fromarray(output)


@app.route("/", methods=["GET", "POST"])
def index():
    result_url = None
    processing_time = None
    chosen_scale = None

    if request.method == "POST":
        if "image" not in request.files:
            flash("Nenhuma imagem enviada.", "error")
            return redirect(url_for("index"))

        file = request.files["image"]

        if file.filename == "":
            flash("Arquivo inválido.", "error")
            return redirect(url_for("index"))

        # scale_option: "2" ou "4"
        scale_option = request.form.get("scale_option", "4")
        if scale_option not in ["2", "4"]:
            scale_option = "4"

        outscale = float(scale_option)
        chosen_scale = outscale

        try:
            t0 = time.time()
            img = Image.open(file.stream).convert("RGB")

            # Redimensiona se necessário para ganhar tempo no CPU
            img = resize_if_needed(img)

            # Upscale
            upscaled_img = upscale_pil_image(img, outscale=outscale)
            t1 = time.time()
            processing_time = round(t1 - t0, 2)

            # Salvar resultado em static/results
            filename = f"{uuid.uuid4().hex}_x{int(outscale)}.png"
            result_path = os.path.join(RESULT_FOLDER, filename)
            upscaled_img.save(result_path, format="PNG")

            # URL pública para o static
            result_url = url_for("static", filename=f"results/{filename}")

        except Exception as e:
            print("Erro ao processar imagem:", e)
            flash(f"Erro ao processar imagem: {e}", "error")
            return redirect(url_for("index"))

    return render_template(
        "index.html",
        result_url=result_url,
        processing_time=processing_time,
        chosen_scale=chosen_scale,
        max_input_side=MAX_INPUT_SIDE
    )


@app.errorhandler(413)
def request_entity_too_large(error):
    flash(f"Arquivo muito grande. Máximo: {MAX_CONTENT_LENGTH_MB}MB.", "error")
    return redirect(url_for("index"))


if __name__ == "__main__":
    # Em produção (EasyPanel + Docker) ideal é rodar com gunicorn,
    # mas para testes locais isso basta:
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=True)
