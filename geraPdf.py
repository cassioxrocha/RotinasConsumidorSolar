from flask import Flask, request, jsonify
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.graphics.barcode import createBarcodeDrawing
#from io import BytesIO
import hashlib
import base64
import locale
#from pydantic import BaseModel
#from typing import List, Union
import logging

logging.basicConfig(filename="meulog.log", level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%d/%m/%Y %H:%M:%S"
)

locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')

app = Flask(__name__)


@app.route('/gera_pdf', methods=['POST'])
def gera_pdf():
    texto = request.json.get('nome_arquivo', '')
    linha1 = request.json.get('linha1', '')
    linha2 = request.json.get('linha2', '')
    qrcode_pix = request.json.get('qrcode_pix', '')
    codigo_boleto = request.json.get('codigo_boleto', '')
    c = canvas.Canvas(texto, pagesize=A4)
    width, height = A4

    with open("qrcode_pix.png", "wb") as f:
      f.write(base64.b64decode(qrcode_pix))
    c.drawImage("qrcode_pix.png",100,200, width=100, height=100)

    barcode = createBarcodeDrawing(
    'I2of5',
    value=codigo_boleto,
    barHeight=40,
    barWidth=1.2,
    humanReadable=True)

    barcode.drawOn(c, x=100, y=height - 150)

    c.drawString(10, 700, linha1)
    c.drawString(10, 600, linha2)
    c.showPage()
    c.save()
    return jsonify({"nome_arquivo": texto})
