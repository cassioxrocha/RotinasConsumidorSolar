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

def modulo10(num):
    soma = 0
    multiplicador = 2

    for n in reversed(num):
        res = int(n) * multiplicador
        if res > 9:
            res = sum(map(int, str(res)))
        soma += res
        multiplicador = 1 if multiplicador == 2 else 2

    resto = soma % 10
    dv = 0 if resto == 0 else 10 - resto
    return str(dv)

def format_linha_digitavel(codigo_barras):
    if len(codigo_barras) != 44:
        raise ValueError("O código de barras deve ter exatamente 44 dígitos.")

    banco = codigo_barras[0:3]
    moeda = codigo_barras[3]
    dv_geral = codigo_barras[4]
    fator_venc = codigo_barras[5:9]
    valor = codigo_barras[9:19]
    campo_livre = codigo_barras[19:]

    campo1 = banco + moeda + campo_livre[0:5]
    dv1 = modulo10(campo1)
    campo1 = campo1[:5] + '.' + campo1[5:] + dv1

    campo2 = campo_livre[5:15]
    dv2 = modulo10(campo2)
    campo2 = campo2[:5] + '.' + campo2[5:] + dv2

    campo3 = campo_livre[15:25]
    dv3 = modulo10(campo3)
    campo3 = campo3[:5] + '.' + campo3[5:] + dv3

    campo4 = dv_geral
    campo5 = fator_venc + valor

    linha_digitavel = f'{campo1} {campo2} {campo3} {campo4} {campo5}'
    return linha_digitavel

@app.route('/linha-digitavel', methods=['POST'])
def gerar_linha_digitavel():
    data = request.get_json()
    codigo_barras = data.get('codigo_barras')

    try:
        linha = format_linha_digitavel(codigo_barras)
        return jsonify({"linha_digitavel": linha})
    except Exception as e:
        return jsonify({"erro": str(e)}), 400

