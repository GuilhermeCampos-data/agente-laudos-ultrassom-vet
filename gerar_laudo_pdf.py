import os
import re
import fitz  # PyMuPDF

PRIMARY_COLOR = "#CD5872"
BG_LIGHT = "#FCF8F7"
BORDER_COLOR = "#E2E8F0"
TEXT_DARK = "#1E293B"
TEXT_BODY = "#334155"
TEXT_MUTED = "#64748B"

A4_WIDTH = 595.28
A4_HEIGHT = 841.89
MARGIN_LEFT = 38.0
MARGIN_RIGHT = 38.0
USABLE_WIDTH = A4_WIDTH - MARGIN_LEFT - MARGIN_RIGHT

HEADER_BANNER_PATH = os.path.join(os.path.dirname(__file__), "assets", "header_banner.png")
FOOTER_BANNER_PATH = os.path.join(os.path.dirname(__file__), "assets", "footer_banner.png")


def create_header_html(dados):
    patient_fields = [
        [("Paciente:", dados.get("paciente", "")), 
         ("Espécie:", dados.get("especie", "")), 
         ("Raça:", dados.get("raca", ""))],
        [("Sexo:", dados.get("sexo", "")), 
         ("Idade:", dados.get("idade", "")), 
         ("Responsável:", dados.get("responsavel", ""))],
        [("Data:", dados.get("data", "")), 
         ("Solicitante:", dados.get("solicitante", "")), 
         ("Clínica/Hospital:", dados.get("clinica", ""))]
    ]
    
    rows_html = ""
    for row in patient_fields:
        cols_html = ""
        for lbl, val in row:
            cols_html += f"""
            <td style="width: 33.33%; background-color: {BG_LIGHT}; border: 1px solid {BORDER_COLOR}; padding: 4px 8px; vertical-align: middle;">
                <span style="font-family: Arial, sans-serif; font-size: 8.5pt; font-weight: bold; color: #2D3748;">{lbl} </span>
                <span style="font-family: Arial, sans-serif; font-size: 8.5pt; color: #1A202C;">{val}</span>
            </td>
            """
        rows_html += f"<tr>{cols_html}</tr>"

    html = f"""
    <div style="font-family: Arial, sans-serif; margin-bottom: 6px;">
        <div style="background-color: {PRIMARY_COLOR}; color: #ffffff; padding: 4px 10px; font-weight: bold; font-size: 10pt; border-radius: 2px;">
            Identificação
        </div>
        <table style="width: 100%; border-collapse: collapse; margin-top: 2px;">
            {rows_html}
        </table>
    </div>
    """
    return html


def create_section_bar_html(title):
    return f"""
    <div style="font-family: Arial, sans-serif; background-color: {PRIMARY_COLOR}; color: #ffffff; padding: 4px 10px; font-weight: bold; font-size: 10pt; border-radius: 2px; margin-top: 8px; margin-bottom: 5px;">
        {title}
    </div>
    """


def create_organ_item_html(nome_orgao, desc):
    clean_title = nome_orgao.strip()
    if not clean_title.endswith(":"):
        clean_title += ":"
    return f"""
    <div style="font-family: Arial, sans-serif; font-size: 9.0pt; line-height: 1.25; margin-bottom: 4px; text-align: justify;">
        <b style="color: {TEXT_DARK};">{clean_title}</b> 
        <span style="color: {TEXT_BODY};">{desc.strip()}</span>
    </div>
    """


def create_conclusion_item_html(item):
    clean_item = re.sub(r'^[*\-•\d\.\s]+', '', item).strip()
    return f"""
    <div style="font-family: Arial, sans-serif; font-size: 9.0pt; line-height: 1.25; margin-bottom: 4px; text-align: justify;">
        <b style="color: {PRIMARY_COLOR}; font-size: 10pt;">* </b>
        <span style="color: {TEXT_DARK};">{clean_item}</span>
    </div>
    """


def create_signature_html():
    return f"""
    <div style="font-family: Arial, sans-serif; text-align: center; margin-top: 10px;">
        <div style="font-size: 8pt; font-style: italic; color: {TEXT_MUTED}; margin-bottom: 8px; line-height: 1.2;">
            A interpretação do resultado deste exame e a conclusão diagnóstica são atos médicos, 
            estes dependem da análise conjunta dos dados clínicos e demais exames do paciente - 
            Consulte o médico veterinário responsável
        </div>
        <div style="color: #94A3B8; font-size: 9pt; margin-bottom: 2px;">
            ____________________________________________________
        </div>
        <div style="font-size: 9.5pt; font-weight: bold; color: {TEXT_DARK};">
            Dra. Nara Pereira do Amaral Campos - CRMV SP 34372
        </div>
        <div style="font-size: 8.5pt; color: {TEXT_MUTED};">
            Médica Veterinária • Diagnóstico por Imagem
        </div>
    </div>
    """


def gerar_laudo_pdf(dados, output_path):
    """
    Gera um laudo ultrassonográfico veterinário em PDF no padrão visual oficial 
    DUDA Medicina Veterinária Diagnóstica utilizando PyMuPDF.
    """
    doc = fitz.open()

    footer_h = 42.0
    footer_bottom_margin = 15.0
    footer_top_y = A4_HEIGHT - footer_bottom_margin - footer_h

    # Helper function to initialize a new page with header/footer
    def start_page(is_first_page=True):
        page = doc.new_page(width=A4_WIDTH, height=A4_HEIGHT)
        cur_y = 15.0
        
        # Header banner
        if os.path.exists(HEADER_BANNER_PATH):
            banner_w = USABLE_WIDTH
            banner_h = banner_w / 7.218  # Aspect ratio ~7.22
            banner_rect = fitz.Rect(MARGIN_LEFT, cur_y, MARGIN_LEFT + banner_w, cur_y + banner_h)
            page.insert_image(banner_rect, filename=HEADER_BANNER_PATH)
            cur_y += banner_h + 8.0
        else:
            cur_y += 30.0

        # Footer banner
        if os.path.exists(FOOTER_BANNER_PATH):
            foot_w = USABLE_WIDTH
            foot_rect = fitz.Rect(MARGIN_LEFT, footer_top_y, MARGIN_LEFT + foot_w, footer_top_y + footer_h)
            page.insert_image(foot_rect, filename=FOOTER_BANNER_PATH)

        return page, cur_y

    current_page, current_y = start_page(is_first_page=True)

    # 1. Header Card (Patient ID)
    header_html = create_header_html(dados)
    rect = fitz.Rect(MARGIN_LEFT, current_y, MARGIN_LEFT + USABLE_WIDTH, current_y + 80.0)
    current_page.insert_htmlbox(rect, header_html)
    current_y += 82.0

    # 2. Section Header: Relatório Ultrassonográfico
    sec_html = create_section_bar_html("Relatório Ultrassonográfico Abdominal")
    rect_sec = fitz.Rect(MARGIN_LEFT, current_y, MARGIN_LEFT + USABLE_WIDTH, current_y + 24.0)
    current_page.insert_htmlbox(rect_sec, sec_html)
    current_y += 26.0

    # 3. Organs List
    orgaos = dados.get("orgaos", [])
    for nome_orgao, desc in orgaos:
        item_html = create_organ_item_html(nome_orgao, desc)
        # Approximate height: ~14pt per line + padding
        char_count = len(nome_orgao) + len(desc)
        est_h = max(20.0, (char_count / 105.0) * 14.0 + 8.0)
        
        if current_y + est_h > (footer_top_y - 20.0):
            current_page, current_y = start_page(is_first_page=False)

        rect_item = fitz.Rect(MARGIN_LEFT, current_y, MARGIN_LEFT + USABLE_WIDTH, current_y + est_h + 30.0)
        unused_y, _ = current_page.insert_htmlbox(rect_item, item_html)
        actual_h = (est_h + 30.0) - unused_y
        current_y += max(18.0, actual_h + 2.0)

    # 4. Section Header: Impressão Diagnóstica
    conclusoes = dados.get("conclusoes", [])
    if conclusoes:
        if current_y + 50.0 > (footer_top_y - 20.0):
            current_page, current_y = start_page(is_first_page=False)

        sec_concl_html = create_section_bar_html("Impressão Diagnóstica")
        rect_concl = fitz.Rect(MARGIN_LEFT, current_y, MARGIN_LEFT + USABLE_WIDTH, current_y + 24.0)
        current_page.insert_htmlbox(rect_concl, sec_concl_html)
        current_y += 26.0

        for item in conclusoes:
            c_html = create_conclusion_item_html(item)
            char_count = len(item)
            est_h = max(18.0, (char_count / 105.0) * 14.0 + 8.0)

            if current_y + est_h > (footer_top_y - 20.0):
                current_page, current_y = start_page(is_first_page=False)

            rect_c = fitz.Rect(MARGIN_LEFT, current_y, MARGIN_LEFT + USABLE_WIDTH, current_y + est_h + 30.0)
            unused_y, _ = current_page.insert_htmlbox(rect_c, c_html)
            actual_h = (est_h + 30.0) - unused_y
            current_y += max(16.0, actual_h + 2.0)

    # 5. Disclaimer and Signature
    sig_html = create_signature_html()
    sig_h = 75.0
    if current_y + sig_h > (footer_top_y - 5.0):
        current_page, current_y = start_page(is_first_page=False)

    rect_sig = fitz.Rect(MARGIN_LEFT, current_y, MARGIN_LEFT + USABLE_WIDTH, current_y + sig_h)
    current_page.insert_htmlbox(rect_sig, sig_html)

    # 6. Grade de 2 colunas com as imagens de ultrassom
    imagens = dados.get("imagens", [])
    if imagens:
        current_page, current_y = start_page(is_first_page=False)
        col_gap = 12.0
        col_w = (USABLE_WIDTH - col_gap) / 2.0
        img_h = col_w * 0.75
        caption_h = 18.0
        row_total_h = img_h + caption_h + 8.0

        for i in range(0, len(imagens), 2):
            if current_y + row_total_h > (footer_top_y - 10.0):
                current_page, current_y = start_page(is_first_page=False)

            for col_idx in range(2):
                if i + col_idx >= len(imagens):
                    break
                img_item = imagens[i + col_idx]
                img_path = img_item.get("path", "")
                legenda = (img_item.get("legenda", "") or "").strip().upper()

                x0 = MARGIN_LEFT + col_idx * (col_w + col_gap)
                x1 = x0 + col_w

                if img_path and os.path.exists(img_path):
                    img_rect = fitz.Rect(x0, current_y, x1, current_y + img_h)
                    current_page.draw_rect(img_rect, color=(0, 0, 0), fill=(0, 0, 0))
                    current_page.insert_image(img_rect, filename=img_path, keep_proportion=True)

                if legenda:
                    cap_rect = fitz.Rect(x0, current_y + img_h + 2.0, x1, current_y + img_h + caption_h)
                    cap_html = f"""<div style="font-family: Arial, sans-serif; font-size: 8.5pt; font-weight: bold; color: {TEXT_DARK}; text-align: center;">{legenda}</div>"""
                    current_page.insert_htmlbox(cap_rect, cap_html)

            current_y += row_total_h

    doc.save(output_path)
    print(f"PDF oficial gerado com sucesso em: {output_path}")
    return output_path


def render_pdf_to_preview_png(pdf_path, output_png_path, page_num=0):
    """
    Renderiza a primeira página (ou página especificada) de um PDF em imagem PNG para prévia.
    """
    doc = fitz.open(pdf_path)
    if len(doc) <= page_num:
        page_num = 0
    page = doc[page_num]
    pix = page.get_pixmap(dpi=150)
    pix.save(output_png_path)
    return output_png_path


if __name__ == "__main__":
    import sys
    sys.path.append(os.path.dirname(__file__))
    sample_dados = {
        "paciente": "Cookie",
        "especie": "Canina",
        "raca": "Mestiça",
        "sexo": "Fêmea Castrada",
        "idade": "8 anos",
        "responsavel": "Elizângela Oliveira",
        "data": "14/11/2026 13:17",
        "solicitante": "Dra. Isabella Borges",
        "clinica": "Bella Vet",
        "orgaos": [
            ("Fígado", "apresentando aumento de dimensões (hepatomegalia), ultrapassando os limites habituais de sua topografia, associado à redução difusa da ecogenicidade do parênquima hepático, ecotextura homogênea."),
            ("Vesícula biliar", "parede espessada (0,24 cm), hiperecogênica e regular apresentando halo hipoecogênico, repleta por conteúdo anecogênico e homogêneo."),
            ("Baço", "dimensões aumentadas, bordas abauladas, superfícies parietal e visceral regulares, ecogenicidade mantida e parênquima discretamente heterogêneo."),
            ("Rins", "com dimensões aumentadas (RE: 6,11 cm / RD: 6,58 cm), apresentando perda parcial da definição e da arquitetura parenquimatosa."),
            ("Vesícula Urinária", "em acentuada distensão, parede preservada medindo 0,17 cm em parede ventral, presença de duas pequenas estruturas ovaladas."),
            ("Útero e Ovários", "não identificados, compatível com ovariohisterectomia prévia.")
        ],
        "conclusoes": [
            "Imagens observadas em vesícula urinária compatíveis com 2 pequenas cistolitíases, de baixa relevância clínica.",
            "Alterações ultrassonográficas renais bilaterais caracterizadas por renomegalia e nefropatia difusa.",
            "Hepatomegalia associada à redução difusa da ecogenicidade do parênquima hepático."
        ]
    }
    out_dir = os.path.join(os.path.dirname(__file__), "laudos_gerados")
    os.makedirs(out_dir, exist_ok=True)
    pdf_path = os.path.join(out_dir, "laudo_Cookie_teste_pymupdf.pdf")
    png_path = os.path.join(out_dir, "laudo_Cookie_preview.png")
    gerar_laudo_pdf(sample_dados, pdf_path)
    render_pdf_to_preview_png(pdf_path, png_path)
    print("Teste concluído com sucesso!")
