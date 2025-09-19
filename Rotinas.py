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


#############################################################################
#           FAZ O FATURAMENTO
#############################################################################
@app.route('/descr_quant_valor', methods=['POST'])
def descr_quant_valor():

    raw = request.data
    try:
        decoded = raw.decode('utf-8')
        logging.info("Payload cru:\n%s", decoded)
        data = request.get_json(force=True)
        logging.info("JSON parseado:\n%s", data)
    except Exception as e:
        logging.info("Erro ao processar payload: %s", e)

    innerdata = data['data']
    emp_item = innerdata['Emp_Item']
    emp_descr = emp_item['Emp_Descr']
    col1_var = emp_item['Col1_Var']
    col2_var = emp_item['Col2_Var']
    col3_var = emp_item['Col3_Var']
    con_descr_list = emp_item['Con_Descr_List']
    con_fat_itens = innerdata['Con_Fat_Itens']
    desc = float(innerdata['Desconto'].replace(",", "."))

    if innerdata['R_kWh'].strip():
        r_kWh = float(innerdata['R_kWh'].replace(",", "."))
    else:
        r_kWh = 0

    if innerdata['R_kWh_BandAmarela'].strip():
        r_kWh_BandAmarela = float(innerdata['R_kWh_BandAmarela'].replace(",", "."))
    else:
        r_kWh_BandAmarela = 0

    if innerdata['R_kWh_BandVermelha'].strip():
        r_kWh_BandVermelha = float(innerdata['R_kWh_BandVermelha'].replace(",", "."))
    else:
        r_kWh_BandVermelha = 0

    quant = 0
    valor = 0
    logging.info(f"con_descr_list: {con_descr_list}")
    for con_descr in con_descr_list:
        for con_fat_item in con_fat_itens:
            if con_descr['Con_Descr'] in con_fat_item['Con_Fat_Item']:
                if con_fat_item["Quant"].strip():
                    quant = quant + float(con_fat_item["Quant"].replace(",", "."))
                if con_fat_item["Valor"].strip():
                    valor = valor + float(con_fat_item["Valor"].replace(",", "."))

    logging.info(f"Quant: {quant}    Valor: {valor}")

    if (col1_var == "Quant") and (col2_var == "R_kWh") and (col3_var == "Col1xCol2"):
        text_col1 = f"{quant:.1f}" + " kWh x " + locale.currency(r_kWh, grouping=True)
        total = quant*r_kWh
        text_col2 = locale.currency(total, grouping=True)
    elif (col1_var == "Quant") and (col2_var == "R_kWh_Desc") and (col3_var == "Col1xCol2"):
        text_col1 = f"{quant:.1f}" + " kWh x " + locale.currency(r_kWh*(1-desc/100), grouping=True)
        total = quant*r_kWh*(1-desc/100)
        text_col2 = locale.currency(total, grouping=True)
    elif (col1_var == "Quant") and (col2_var == "R_kWh_BandAmarela") and (col3_var == "Col1xCol2"):
        text_col1 = f"{quant:.1f}" + " kWh x " + locale.currency(r_kWh_BandAmarela, grouping=True)
        total = quant*r_kWh_BandAmarela
        text_col2 = locale.currency(total, grouping=True)
    elif (col1_var == "Quant") and (col2_var == "R_kWh_BandVermelha") and (col3_var == "Col1xCol2"):
        text_col1 = f"{quant:.1f}" + " kWh x " + locale.currency(r_kWh_BandVermelha, grouping=True)
        total = quant*r_kWh_BandVermelha
        text_col2 = locale.currency(total, grouping=True)
    elif (col3_var == "Valor"):
        text_col1 = ""
        total = valor
        text_col2 = locale.currency(valor, grouping=True)
    else:
        text_col1 = ""
        total = 0
        text_col2 = ""

    logging.info(f"Text_col0: {emp_descr}    Text_col1: {text_col1}    Text_col2: {text_col2}")


    return jsonify({
        "Text_Col0": emp_descr,
        "Text_Col1": text_col1,
        "Text_Col2": text_col2,
        "Total": total
    })


#############################################################################
#           CONVERTE O CODIGO DE BARRAS EM LINHA DIGITAVEL
#############################################################################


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

#############################################################################
#           CONVERTE ITENS DA CONCESSIONARIA PARA ITENS DA EMPRESA
#############################################################################

@app.route('/processar-lista', methods=['POST'])
def processar_lista():
    data = request.get_json()
    if not data or 'data' not in data:
        return jsonify({"error": "JSON deve conter chave 'data'"}), 400

    lista = data['data']
    textos = []
    numeros = []

    for item in lista:
        if isinstance(item, str):
            textos.append(item.upper())
        elif isinstance(item, (int, float)):
            numeros.append(item * 2)

    return jsonify({
        "textos": textos,
        "numeros": numeros
    })

#############################################################################
#                         GERA O HASH DE UM ARQUIVO
#############################################################################

def gerar_hash_arquivo(conteudo_bytes):
    sha256 = hashlib.sha256()
    sha256.update(conteudo_bytes)
    return sha256.hexdigest()

@app.route('/calcular_hash', methods=['POST'])
def calcular_hash():
    if 'arquivo' not in request.files:
        return jsonify({"erro": "Arquivo não enviado"}), 400

    arquivo = request.files['arquivo']
    conteudo = arquivo.read()

    hash_arquivo = gerar_hash_arquivo(conteudo)

    return jsonify({"hash": hash_arquivo})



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
