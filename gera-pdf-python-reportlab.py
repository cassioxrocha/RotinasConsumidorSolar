from flask import Flask, request, send_file
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.graphics.barcode import code128
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing

app = Flask(__name__)

def add_barcode(c, value, x, y, width=150*mm, height=10*mm):
    barcode = code128.Code128(value, barHeight=height, barWidth=0.5)
    barcode.drawOn(c, x, y)

def add_qr_code(c, value, x, y, size=30*mm):
    qr = QrCodeWidget(value)
    d = Drawing(size, size)
    d.add(qr)
    d.drawOn(c, x, y)

def generate_invoice_pdf(data):
    buffer = BytesIO()
    p = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    styles = getSampleStyleSheet()

    # Barra laranja lateral esquerda
    p.setFillColor(colors.orange)
    p.rect(0, 0, 10*mm, height, fill=1, stroke=0)
    p.setFillColor(colors.black)
    
    # Barcode no topo
    barcode_value = data.get('barcode', '46191.11000 00000.000334 47537.425010 6 11110000039275')
    add_barcode(p, barcode_value, 20*mm, height - 30*mm)

    # Logo (simulado como texto, substitua por imagem se tiver)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(width - 60*mm, height - 20*mm, "CONSUMIDOR")

    # Título principal
    p.setFont("Helvetica-Bold", 16)
    p.drawString(20*mm, height - 50*mm, "Fatura de Cobrança")

    # Dados à direita
    p.setFont("Helvetica", 10)
    p.drawString(width - 100*mm, height - 40*mm, "Associação dos Consumidores de")
    p.drawString(width - 100*mm, height - 45*mm, "Energia Solar")
    p.drawString(width - 100*mm, height - 50*mm, "57.581.067/0001-84")

    # Data de Emissão, N° Instalação, etc.
    p.drawString(20*mm, height - 70*mm, f"Data de Emissão: {data.get('emission_date', '03/08/2025')}")
    p.drawString(20*mm, height - 80*mm, f"N° da Instalação: {data.get('installation_number', '690306362')}")
    p.drawString(width - 100*mm, height - 70*mm, "Referente a:")
    p.drawString(width - 100*mm, height - 80*mm, data.get('reference', 'AGO/2025'))

    # Fatura para
    p.drawString(20*mm, height - 100*mm, "Fatura para:")
    p.drawString(20*mm, height - 110*mm, data.get('client_name', 'DO MAR ITUMBIARA LTDA'))
    p.drawString(20*mm, height - 120*mm, data.get('address', 'RUA PE FLORENTINO, N. 26, - SALA 3'))
    p.drawString(20*mm, height - 130*mm, data.get('sector', 'SETOR CENTRAL'))
    p.drawString(20*mm, height - 140*mm, f"CEP: {data.get('cep', '75503163')} ITUMBIARA GO Brasil")

    # Valor da Fatura
    p.setFont("Helvetica-Bold", 12)
    p.drawString(width - 100*mm, height - 100*mm, "Valor da Fatura")
    p.drawString(width - 100*mm, height - 110*mm, data.get('total_value', 'R$392,75'))
    p.setFont("Helvetica", 10)
    p.drawString(width - 100*mm, height - 120*mm, data.get('due_date', '22/08/2025'))

    # Tabela 1: Cobrança COM Desconto
    y_pos = height - 170*mm
    p.drawString(20*mm, y_pos, "Descrição da Cobrança pela Empresa / COM Desconto")
    table_data = [
        ['Descrição', 'Quantidade', 'Valor'],
        ['Iluminação Pública, Multas, Juros, Encargos, ...', '', data.get('public_lighting_value', 'R$ 32.21')],
        ['Energia Solar Fornecida', data.get('quantity', '430.0 kWh x R$0.94'), data.get('solar_energy_value', 'R$ 360.54')],
    ]
    table = Table(table_data, colWidths=[100*mm, 50*mm, 40*mm])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black),
    ]))
    table.wrapOn(p, 20*mm, y_pos - 20*mm)
    table.drawOn(p, 20*mm, y_pos - 40*mm)

    # Total tabela 1
    p.drawString(width - 60*mm, y_pos - 50*mm, data.get('total_with_discount', 'R$392.75'))

    # Título segunda seção
    y_pos -= 60*mm
    p.setFillColor(colors.orange)
    p.rect(20*mm, y_pos, width - 40*mm, 10*mm, fill=1, stroke=0)
    p.setFillColor(colors.black)
    p.setFont("Helvetica-Bold", 12)
    p.drawString(25*mm, y_pos + 2*mm, "QUANTO VOCE PAGARIA SEM O BENEFICIO ACIMA")

    # Tabela 2: Cobrança SEM Desconto
    y_pos -= 20*mm
    p.setFont("Helvetica", 10)
    p.drawString(20*mm, y_pos, "Descrição da Cobrança pela Empresa / SEM Desconto")
    table_data2 = [
        ['Descrição', 'Quantidade', 'Valor'],
        ['Iluminação Pública, Multas, Juros, Encargos, ...', '', data.get('public_lighting_no_discount', 'R$ 32.21')],
        ['Energia Consumida', data.get('quantity_no_discount', '430.0 kWh x R$1.05'), data.get('consumed_energy_value', 'R$ 450.68')],
    ]
    table2 = Table(table_data2, colWidths=[100*mm, 50*mm, 40*mm])
    table2.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.grey),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,0), 12),
        ('BACKGROUND', (0,1), (-1,-1), colors.beige),
        ('GRID', (0,0), (-1,-1), 1, colors.black),
    ]))
    table2.wrapOn(p, 20*mm, y_pos - 20*mm)
    table2.drawOn(p, 20*mm, y_pos - 40*mm)

    # Total tabela 2
    p.drawString(width - 60*mm, y_pos - 50*mm, data.get('total_no_discount', 'R$482.89'))

    # Textos adicionais
    y_pos -= 60*mm
    p.drawString(20*mm, y_pos, "Em caso de atraso, juros de mora de 1% ao mês calculados pro rata die (0,0333%) e")
    p.drawString(20*mm, y_pos - 5*mm, "multa de 2%.")
    p.drawString(20*mm, y_pos - 15*mm, "Lembre-se: você deve pagar apenas essa fatura, a fatura da distribuidora")
    p.drawString(20*mm, y_pos - 20*mm, "será paga por nós.")
    p.drawString(20*mm, y_pos - 30*mm, "SEM desconto: R$ 482,89")
    p.drawString(20*mm, y_pos - 40*mm, "COM desconto: R$ 392,75")
    p.drawString(20*mm, y_pos - 50*mm, "ECONOMIA: R$90,14")

    # QR Code
    qr_value = data.get('qr_value', '[ 00020101226900014br.gov.bcb.pix2569pix.asaas.com/qr/icbvbv8386013-7631-4254-8077-71cd890207520700300035896582BR5925ASSOCIACAO DE CONSUMIDORE6009Itumbiara61087550316362070503***6304C5D ]')
    add_qr_code(p, qr_value, 20*mm, y_pos - 100*mm)

    # Texto abaixo QR
    p.drawString(60*mm, y_pos - 80*mm, "Copie e Cole o código entre [ ]")

    p.save()
    buffer.seek(0)
    return buffer

@app.route('/generate_invoice', methods=['POST'])
def generate():
    data = request.json
    pdf_buffer = generate_invoice_pdf(data)
    return send_file(pdf_buffer, as_attachment=True, download_name='fatura.pdf', mimetype='application/pdf')

if __name__ == '__main__':
    app.run(debug=True)