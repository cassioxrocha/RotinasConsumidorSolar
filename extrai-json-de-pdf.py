import json
import pdfplumber
import pandas as pd
import re

def extrair_dados_fatura(pdf_path):
    """
    Extrai dados de uma fatura da Equatorial Goiás, separando detalhes de cada item da tabela.
    Retorna um dicionário JSON com seções como cliente, período, lançamentos, impostos, totais, etc.
    """
    dados = {
        "cliente": {},
        "periodo": {},
        "consumo": {},
        "lancamentos": [],  # Lista com detalhes separados para cada item
        "impostos": {},
        "totais": {},
        "beneficios": {},
        "informacoes_gerais": {},
        "notificacoes": ""
    }
    
    with pdfplumber.open(pdf_path) as pdf:
        texto_completo = ""
        tabelas = []
        for page in pdf.pages:
            texto_completo += page.extract_text() or ""
            tabelas.extend(page.extract_tables() or [])
    
    # Extração de dados básicos com regex
    # Cliente
    nome_match = re.search(r'([A-Z\s&\.]+)\nCNPJ/CPF:\s*([\d./-]+)', texto_completo)
    if nome_match:
        dados["cliente"]["nome"] = nome_match.group(1).strip()
        dados["cliente"]["cnpj_cpf"] = nome_match.group(2)
    
    endereco_match = re.search(r'RUA\s*[\w\s,.\d]+SETOR CENTRAL\s*CEP:\s*[\d]+ ITUMBIARA GO BRASIL', texto_completo)
    dados["cliente"]["endereco"] = endereco_match.group(0).strip() if endereco_match else "Não encontrado"
    
    # Período
    emissao_match = re.search(r'Data da emissão\s*(\d{2}/\d{2}/\d{4})', texto_completo)
    dados["periodo"]["emissao"] = emissao_match.group(1) if emissao_match else "Não encontrado"
    
    vencimento_match = re.search(r'Vencimento\s*(\d{2}/\d{2}/\d{4})', texto_completo)
    dados["periodo"]["vencimento"] = vencimento_match.group(1) if vencimento_match else "Não encontrado"
    
    referencia_match = re.search(r'Conta referente a\s*([A-Z]{3}/\d{4})', texto_completo)
    dados["periodo"]["referencia"] = referencia_match.group(1) if referencia_match else "Não encontrado"
    
    # Consumo total
    consumo_total_match = re.search(r'CONSUMO\s*-\s*ENERGIA ATIVA\s*-\s*KWH\s*([\d.,]+)', texto_completo)
    dados["consumo"]["total_kwh"] = consumo_total_match.group(1).replace(',', '.') if consumo_total_match else "Não encontrado"
    
    # Impostos (extraídos do texto geral)
    icms_match = re.search(r'ICMS\s*\d+%\s*[\d.,]+\s*([\d.,]+)', texto_completo)
    dados["impostos"]["icms"] = icms_match.group(1).replace(',', '.') if icms_match else "Não encontrado"
    
    pis_cofins_match = re.search(r'PIS/COFINS\s*\d+,\d+%\s*[\d.,]+\s*([\d.,]+)', texto_completo)
    dados["impostos"]["pis_cofins"] = pis_cofins_match.group(1).replace(',', '.') if pis_cofins_match else "Não encontrado"
    
    contrib_ilum_match = re.search(r'CONTRIB\. ILUM\. PÚBLICA\s*-\s*MUNICIPAL\s*([\d.,]+)', texto_completo)
    dados["impostos"]["contrib_iluminacao"] = contrib_ilum_match.group(1).replace(',', '.') if contrib_ilum_match else "Não encontrado"
    
    # Totais
    total_geral_match = re.search(r'TOTAL\s*[\d.,]+\s*[\d.,]+\s*[\d.,]+\s*([\d.,]+)', texto_completo)
    dados["totais"]["valor_total"] = total_geral_match.group(1).replace(',', '.') if total_geral_match else "Não encontrado"
    
    # Benefícios SCEE
    beneficio_scee_match = re.search(r'BENEFÍCIO TARIFÁRIO LÍQUIDO SCEE\s*(-?[\d.,]+)', texto_completo)
    dados["beneficios"]["scee_liquido"] = beneficio_scee_match.group(1).replace(',', '.') if beneficio_scee_match else "Não encontrado"
    
    # Notificações
    notificacao_match = re.search(r'NOTIFICAÇÃO:.*?(DESCONSIDERE SE FOI PAGO\)\.?.*?ANTERIORMENTE\.', texto_completo, re.DOTALL)
    dados["notificacoes"] = notificacao_match.group(0).strip() if notificacao_match else "Nenhuma notificação encontrada"
    
    # Extração de lançamentos da tabela com detalhes separados
    if tabelas:
        for tabela in tabelas:
            if len(tabela) > 1 and any("Item da fatura" in row for row in tabela):
                headers = [h for h in tabela[0] if h]
                # Normaliza headers com base na fatura fornecida
                expected_headers = ["Item da fatura", "Unid", "Quant", "Preço unit (R$)", "Valor (R$)", "PIS/COFINS (R$)", "ICMS (R$)", "ICMS (%)", "Tarifa (R$)", "Tributos"]
                header_map = {h.lower().strip(): h for h in headers if h}
                mapped_headers = [header_map.get(exp.lower().strip(), exp) for exp in expected_headers]
                
                rows = tabela[1:]
                df = pd.DataFrame(rows, columns=mapped_headers)
                
                # Converte colunas numéricas, tratando valores ausentes
                numeric_cols = ["Quant", "Preço unit (R$)", "Valor (R$)", "PIS/COFINS (R$)", "ICMS (R$)", "Tarifa (R$)", "Tributos"]
                for col in numeric_cols:
                    if col in df.columns:
                        df[col] = df[col].str.replace(',', '.').replace('', '0').astype(float, errors='ignore')
                
                # Adiciona cada linha como um dicionário na lista de lançamentos
                for _, row in df.iterrows():
                    item = {
                        "item": row["Item da fatura"] if "Item da fatura" in row else "",
                        "unidade": row["Unid"] if "Unid" in row else "",
                        "quantidade": float(row["Quant"]) if "Quant" in row and pd.notna(row["Quant"]) else 0,
                        "preco_unitario": float(row["Preço unit (R$)"]) if "Preço unit (R$)" in row and pd.notna(row["Preço unit (R$)"]) else 0,
                        "valor": float(row["Valor (R$)"]) if "Valor (R$)" in row and pd.notna(row["Valor (R$)"]) else 0,
                        "pis_cofins": float(row["PIS/COFINS (R$)"]) if "PIS/COFINS (R$)" in row and pd.notna(row["PIS/COFINS (R$)"]) else 0,
                        "icms": float(row["ICMS (R$)"]) if "ICMS (R$)" in row and pd.notna(row["ICMS (R$)"]) else 0,
                        "icms_percentual": row["ICMS (%)"] if "ICMS (%)" in row else "",
                        "tarifa": float(row["Tarifa (R$)"]) if "Tarifa (R$)" in row and pd.notna(row["Tarifa (R$)"]) else 0,
                        "tributos": float(row["Tributos"]) if "Tributos" in row and pd.notna(row["Tributos"]) else 0
                    }
                    dados["lancamentos"].append(item)
                break
    
    # Fallback para texto se tabela não for encontrada
    if not dados["lancamentos"]:
        lancamentos_section = re.search(r'FORNECIMENTO(.*?)TOTAL', texto_completo, re.DOTALL)
        if lancamentos_section:
            linhas = [l.strip() for l in lancamentos_section.group(1).split('\n') if l.strip()]
            current_item = {}
            for linha in linhas:
                if not linha or re.match(r'^\d', linha) or linha.startswith('kWh'):
                    if current_item and "item" in current_item:
                        dados["lancamentos"].append(current_item)
                        current_item = {}
                elif not current_item:
                    current_item = {"item": linha, "detalhes": ""}
                else:
                    current_item["detalhes"] = current_item.get("detalhes", "") + " " + linha
            if current_item and "item" in current_item:
                dados["lancamentos"].append(current_item)
    
    # Salvar em JSON
    with open('fatura_extraida.json', 'w', encoding='utf-8') as f:
        json.dump(dados, f, ensure_ascii=False, indent=4, default=str)
    
    return dados

# Exemplo de uso
if __name__ == "__main__":
    pdf_caminho = "C:/Users/cxroc/Downloads/690149220.pdf"  # Substitua pelo caminho do PDF salvo a partir da imagem
    resultado = extrair_dados_fatura(pdf_caminho)
    print(json.dumps(resultado, ensure_ascii=False, indent=4))