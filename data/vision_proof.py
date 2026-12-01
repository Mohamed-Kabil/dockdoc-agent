"""Preuve de vision : image avec un code aléatoire AL-xxxx, lu exactement ; sans image, le modèle doit dire qu'il n'en voit pas.
Usage (dossier du projet) : uv run python data/vision_proof.py"""
import io
import random
import sys

from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel

sys.path.insert(0, ".")
import maintidoc as m  # noqa: E402


class Seen(BaseModel):
    image_received: bool  # une image est-elle jointe ?
    code: str             # code lu, "" si aucune image


code = f"AL-{random.randint(0, 9999):04d}"
im = Image.new("RGB", (640, 200), "white")
ImageDraw.Draw(im).text((60, 50), code, fill="black", font=ImageFont.truetype("arial.ttf", 90))
buf = io.BytesIO()
im.save(buf, "PNG")
ask = ("Une image est-elle jointe à ce message ? Si oui, recopie exactement le code qu'elle affiche. "
       "Si aucune image n'est jointe, image_received=false et code=\"\" : n'invente rien.")
with_img = m.llm_json(Seen, [("user", [{"type": "text", "text": ask}, m.image_part(buf.getvalue())])])
no_img = m.llm_json(Seen, [("user", [{"type": "text", "text": ask}])])
ok1 = with_img.image_received and with_img.code.strip() == code
ok2 = not no_img.image_received and not no_img.code.strip()
print(f"provider={m.PROVIDER} model={m.VLM_MODEL}")
print(f"with image : expected {code} got {with_img.model_dump()} -> {'PASS' if ok1 else 'FAIL'}")
print(f"no image   : got {no_img.model_dump()} -> {'PASS' if ok2 else 'FAIL'}")
sys.exit(0 if ok1 and ok2 else 1)
