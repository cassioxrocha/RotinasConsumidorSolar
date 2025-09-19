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


