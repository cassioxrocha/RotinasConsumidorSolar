from flask import Flask, request, jsonify

import hashlib
import locale

import logging

logging.basicConfig(filename="meulog.log", level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    datefmt="%d/%m/%Y %H:%M:%S"
)

locale.setlocale(locale.LC_ALL, 'pt_BR.UTF-8')

app = Flask(__name__)

#############################################################################
#                         CALCULA O HASH DE UM ARQUIVO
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



