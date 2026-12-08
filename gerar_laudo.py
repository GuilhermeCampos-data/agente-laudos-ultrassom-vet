import re as _re
def _clean_xml(v):
    return _re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", str(v)) if v is not None else ""
import os
import re
import docx
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    for shd in tcPr.findall(qn('w:shd')):
        tcPr.remove(shd)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=80, bottom=80, left=120, right=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def set_cell_borders(cell, top=None, bottom=None, left=None, right=None):
    tcPr = cell._tc.get_or_add_tcPr()
    for b in tcPr.findall(qn('w:tcBorders')):
        tcPr.remove(b)
        
    def border_tag(name, border_def):
        if border_def is None:
            return f'<w:{name} w:val="none"/>'
        val = border_def.get('val', 'single')
        sz = border_def.get('sz', '4')
        space = border_def.get('space', '0')
        color = border_def.get('color', 'auto')
        return f'<w:{name} w:val="{val}" w:sz="{sz}" w:space="{space}" w:color="{color}"/>'

    xml = (
        f'<w:tcBorders {nsdecls("w")}>'
        f'{border_tag("top", top)}'
        f'{border_tag("left", left)}'
        f'{border_tag("bottom", bottom)}'
        f'{border_tag("right", right)}'
        f'</w:tcBorders>'
    )
    tcPr.append(parse_xml(xml))

def create_section_header_bar(doc, title_text):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    
    cell = tbl.cell(0, 0)
    cell.width = Cm(18.0)
    set_cell_background(cell, "CD5872")
    set_cell_margins(cell, top=70, bottom=70, left=140, right=140)
    set_cell_borders(cell, None, None, None, None)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    
    run = p.add_run(title_text)
    run.font.name = "Arial"
    run.font.size = Pt(10.5)
    run.font.bold = True
    run.font.color.rgb = RGBColor(255, 255, 255)
    
    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(0)
    p_spacer.paragraph_format.space_after = Pt(4)
    p_spacer.paragraph_format.line_spacing = Pt(2)
    return tbl

def gerar_laudo_oficial(dados, output_path):
    """
    Gera um laudo ultrassonográfico veterinário no padrão visual oficial DUDA Medicina Veterinária Diagnóstica.
    
    dados: dicionário contendo:
      - 'paciente': str
      - 'especie': str
      - 'raca': str
      - 'sexo': str
      - 'idade': str
      - 'responsavel': str
      - 'data': str
      - 'solicitante': str
      - 'clinica': str
      - 'orgaos': lista de tuplas (nome_orgao, descricao)
      - 'conclusoes': lista de strings com os tópicos da Impressão Diagnóstica
    """
    doc = docx.Document()
    
    for section in doc.sections:
        section.page_width = Cm(21.0)
        section.page_height = Cm(29.7)
        section.left_margin = Cm(1.5)
        section.right_margin = Cm(1.5)
        section.top_margin = Cm(1.0)
        section.bottom_margin = Cm(1.0)
        section.header_distance = Cm(0.5)
        section.footer_distance = Cm(0.5)
        
    usable_width = Cm(18.0)
    
    # 1. Header Banner
    banner_path = os.path.abspath("assets/header_banner.png")
    if os.path.exists(banner_path):
        p_banner = doc.add_paragraph()
        p_banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_banner.paragraph_format.space_before = Pt(0)
        p_banner.paragraph_format.space_after = Pt(6)
        run_banner = p_banner.add_run()
        run_banner.add_picture(banner_path, width=usable_width)
        
    # 2. Identificação Section
    create_section_header_bar(doc, "Identificação")
    
    tbl_patient = doc.add_table(rows=3, cols=3)
    tbl_patient.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_patient.autofit = False
    col_w = Cm(6.0)
    border_subtle = {'val': 'single', 'sz': '4', 'color': 'E2E8F0'}
    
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
    
    for r_idx, row in enumerate(tbl_patient.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_w
            set_cell_background(cell, "FCF8F7")
            set_cell_margins(cell, top=70, bottom=70, left=110, right=110)
            set_cell_borders(cell, top=border_subtle, bottom=border_subtle, left=border_subtle, right=border_subtle)
            
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            
            lbl, val = patient_fields[r_idx][c_idx]
            run_lbl = p.add_run(lbl + " ")
            run_lbl.font.name = "Arial"
            run_lbl.font.size = Pt(9.0)
            run_lbl.font.bold = True
            run_lbl.font.color.rgb = RGBColor(45, 55, 72)
            
            run_val = p.add_run(val)
            run_val.font.name = "Arial"
            run_val.font.size = Pt(9.0)
            run_val.font.color.rgb = RGBColor(26, 32, 44)
            
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(6)
    p_sp.paragraph_format.line_spacing = Pt(3)
    
    # 3. Relatório Ultrassonográfico Abdominal
    create_section_header_bar(doc, "Relatório Ultrassonográfico Abdominal")
    
    for nome_orgao, desc in dados.get("orgaos", []):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        
        # Ensure title ends with colon if not present
        clean_title = nome_orgao.strip()
        if not clean_title.endswith(":"):
            clean_title += ":"
            
        run_title = p.add_run(clean_title + " ")
        run_title.font.name = "Arial"
        run_title.font.size = Pt(9.5)
        run_title.font.bold = True
        run_title.font.color.rgb = RGBColor(30, 41, 59)
        
        run_body = p.add_run(desc.strip())
        run_body.font.name = "Arial"
        run_body.font.size = Pt(9.5)
        run_body.font.color.rgb = RGBColor(51, 65, 85)
        
    p_sp2 = doc.add_paragraph()
    p_sp2.paragraph_format.space_before = Pt(0)
    p_sp2.paragraph_format.space_after = Pt(6)
    p_sp2.paragraph_format.line_spacing = Pt(3)
    
    # 4. Impressão Diagnóstica
    create_section_header_bar(doc, "Impressão Diagnóstica")
    
    for item in dados.get("conclusoes", []):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        
        run_bullet = p.add_run("* ")
        run_bullet.font.name = "Arial"
        run_bullet.font.size = Pt(9.5)
        run_bullet.font.bold = True
        run_bullet.font.color.rgb = RGBColor(205, 88, 114)
        
        clean_item = re.sub(r'^[*\-•\d\.\s]+', '', item).strip()
        run_txt = p.add_run(clean_item)
        run_txt.font.name = "Arial"
        run_txt.font.size = Pt(9.5)
        run_txt.font.color.rgb = RGBColor(30, 41, 59)
        
    # 5. Disclaimer Médico
    p_disc = doc.add_paragraph()
    p_disc.paragraph_format.space_before = Pt(10)
    p_disc.paragraph_format.space_after = Pt(12)
    p_disc.paragraph_format.line_spacing = 1.15
    p_disc.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    run_disc = p_disc.add_run(
        "A interpretação do resultado deste exame e a conclusão diagnóstica são atos médicos, "
        "estes dependem da análise conjunta dos dados clínicos e demais exames do paciente - "
        "Consulte o médico veterinário responsável"
    )
    run_disc.font.name = "Arial"
    run_disc.font.size = Pt(8.5)
    run_disc.font.italic = True
    run_disc.font.color.rgb = RGBColor(100, 116, 139)
    
    # 6. Assinatura Limpa
    p_sig_line = doc.add_paragraph()
    p_sig_line.paragraph_format.space_before = Pt(8)
    p_sig_line.paragraph_format.space_after = Pt(2)
    p_sig_line.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    run_sig_line = p_sig_line.add_run("____________________________________________________")
    run_sig_line.font.name = "Arial"
    run_sig_line.font.size = Pt(9.0)
    run_sig_line.font.color.rgb = RGBColor(148, 163, 184)
    
    p_sig_name = doc.add_paragraph()
    p_sig_name.paragraph_format.space_before = Pt(2)
    p_sig_name.paragraph_format.space_after = Pt(1)
    p_sig_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    run_sig_name = p_sig_name.add_run("Dra. Nara Pereira do Amaral Campos - CRMV SP 34372")
    run_sig_name.font.name = "Arial"
    run_sig_name.font.size = Pt(10.0)
    run_sig_name.font.bold = True
    run_sig_name.font.color.rgb = RGBColor(30, 41, 59)
    
    p_sig_sub = doc.add_paragraph()
    p_sig_sub.paragraph_format.space_before = Pt(1)
    p_sig_sub.paragraph_format.space_after = Pt(10)
    p_sig_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    run_sig_sub = p_sig_sub.add_run("Médica Veterinária • Diagnóstico por Imagem")
    run_sig_sub.font.name = "Arial"
    run_sig_sub.font.size = Pt(8.5)
    run_sig_sub.font.color.rgb = RGBColor(100, 116, 139)
    
    # 7. Footer Banner
    footer_path = os.path.abspath("assets/footer_banner.png")
    if os.path.exists(footer_path):
        p_footer = doc.add_paragraph()
        p_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_footer.paragraph_format.space_before = Pt(4)
        p_footer.paragraph_format.space_after = Pt(0)
        run_foot = p_footer.add_run()
        run_foot.add_picture(footer_path, width=usable_width)
        
    for p in doc.paragraphs:
        for r in p.runs: r.text = _clean_xml(r.text)
    for t in doc.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for r in p.runs: r.text = _clean_xml(r.text)
    doc.save(output_path)
    print(f"Laudo gerado com sucesso em: {output_path}")

dados_cookie = {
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
        ("Vesícula biliar", "parede espessada (0,24 cm), hiperecogênica e regular apresentando halo hipoecogênico, repleta por conteúdo anecogênico e homogêneo. Não existem evidências de alterações em vias biliares intra ou extra hepáticas."),
        ("Baço", "dimensões aumentadas, bordas abauladas, superfícies parietal e visceral regulares, ecogenicidade mantida e parênquima discretamente heterogêneo devido à pequenas áreas de aspecto puntiformes dispersas pelo parênquima."),
        ("Estômago", "discretamente dilatado por conteúdo alimentar, estratificação parietal preservada e espessura aumentada nas porções passíveis de avaliação, medindo 0,62 cm em região dorsal de corpo gástrico. Peristaltismo aumentado/diminuído/evolutivo."),
        ("Alças Intestinais", "distribuição habitual, paredes com estratificação parietal preservada e espessura dentro da normalidade (duodeno descendente: 0,51 cm; segmentos jejunais: 0,35 cm; íleo: 0,52 cm e cólon: 0,18 cm), com conteúdo gasoso e mucoso luminal em intestino delgado e hiperecogênico (fecal) em cólon. Peristaltismo presente e evolutivo. Presença de inúmeras estriações perpendiculares em camada mucosa de duodeno descendente."),
        ("Rins", "com dimensões aumentadas (RE: 6,11 cm / RD: 6,58 cm), apresentando perda parcial da definição e da arquitetura parenquimatosa, associada ao aumento difuso da ecogenicidade cortical e à presença de múltiplos focos hiperecogênicos distribuídos pelo parênquima medular. Não há sinais de litíases ou hidronefrose. Vasos interlobares evidentes."),
        ("Vesícula Urinária", "em acentuada distensão, parede preservada medindo 0,17 cm em parede ventral, mucosa regular e conteúdo anecogênico homogêneo. Presença de duas pequenas estruturas ovaladas, hiperecogênicas, medindo cerca de 0,26 cm e 0,28 cm, formando sombra acústica."),
        ("Adrenais", "contornos regulares, formato habitual, ecogenicidade mantida, ecotextura homogênea, medindo esq.: 2,94 cm x 0,83 cm x 0,91 cm e dir.: 2,65 cm x 0,86 cm x 0,79 cm, em correspondência à comprimento x altura na margem cranial x altura na margem caudal, respectivamente."),
        ("Pâncreas", "ramo pancreático direito apresentando aumento de dimensões, medindo cerca de 1,55 cm, com preservação da ecogenicidade e ecotextura do parênquima."),
        ("Útero e Ovários", "não identificados, compatível com ovariohisterectomia prévia."),
        ("Linfonodos", "Linfonodos hepáticos apresentando dimensões acentuadamente aumentadas, medindo cerca de 5,87 cm x 6,19 cm, morfologia e arquitetura parenquimatosa alteradas, com ecotextura heterogênea, associados à extensão infiltrativa para o lúmen da veia cava caudal, em segmento cranial ao rim direito, medindo cerca de 2,80 cm x 1,21 cm, amplamente vascularizada ao mapeamento colorido do Power Doppler, determinando comprometimento vascular de repercussão hemodinâmica em suas ramificações. Expansão neoplásica circunjacente à artéria aorta abdominal, em segmento superior, sem extensão infiltrativa intraluminal."),
        ("Cavidade Peritoneal / Líquido Livre", "Ausência de líquido livre peritoneal."),
        ("Outros Achados / Cavidade Torácica", "Presença de moderada quantidade de líquido anecogênico e homogêneo em cavidade torácica em hemitórax direito.")
    ],
    "conclusoes": [
        "Imagens observadas em vesícula urinária compatíveis com 2 pequenas cistolitíases, de baixa relevância clínica.",
        "Alterações ultrassonográficas renais bilaterais caracterizadas por renomegalia, aumento da ecogenicidade cortical, focos hiperecogênicos medulares difusos e perda parcial da definição parenquimatosa, sugestivas de nefropatia difusa, com possibilidade de componente inflamatório ou infiltrativo. Considerar, entre os diagnósticos diferenciais, processos nefropáticos agudos ou agudizados, doença renal tubulointersticial e, conforme o contexto clínico-laboratorial, doença infiltrativa renal.",
        "Achado em duodeno descendente pode estar relacionado a processo inflamatório crônico (vasos lácteos evidentes) ou enteropatia perdedora de proteína.",
        "Imagem em baço compatível com hematopoiese extramedular / hiperplasia linfoide / esplenite inflamatória ou infecciosa, correlacionar com hemograma complementar.",
        "Achado em estômago está relacionado a processo inflamatório (gastropatia difusa leve).",
        "Hepatomegalia associada à redução difusa da ecogenicidade do parênquima hepático, achados que podem estar relacionados a alterações hepatocelulares difusas, de caráter inflamatório, congestivo ou infiltrativo, devendo ser correlacionados aos dados clínicos e laboratoriais (hepatite aguda / congestão hepática passiva associada a alterações hemodinâmicas como insuficiência cardíaca direita ou obstrução do retorno venoso / edema hepatocelular associado a agressões tóxicas, hipóxicas ou metabólicas / processos infiltrativos difusos incluindo doenças linfoproliferativas e outras infiltrações celulares / hepatopatias infecciosas ou sistêmicas).",
        "Neoplasia expansiva em linfonodos hepáticos, com infiltração de veia cava caudal, em seu segmento cranial ao rim direito e envolvimento circunjacente de aorta abdominal em segmento superior.",
        "Moderada efusão pleural.",
        "Aumento das dimensões pancreáticas, de caráter inespecífico, podendo estar associado a alterações proliferativas, hiperplásicas ou reacionais do parênquima (pâncreas hiperestimulado secundário a patologias hepatobiliares e/ou gastrointestinais; pancreatite crônica não agudizada; condições hiperglicêmicas / diabetes mellitus).",
        "Colecistite associada à edema. Esta alteração está relacionada à cardiopatia / hipoalbuminemia / intoxicação / anafilaxia / processo inflamatório sistêmico."
    ]
}

if __name__ == "__main__":
    os.makedirs("laudos_gerados", exist_ok=True)
    gerar_laudo_oficial(dados_cookie, "laudos_gerados/laudo_Cookie_14112026.docx")
