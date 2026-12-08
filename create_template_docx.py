import os
import docx
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, fill_hex):
    """Sets cell background color."""
    tcPr = cell._tc.get_or_add_tcPr()
    # Remove existing shading if any
    for shd in tcPr.findall(qn('w:shd')):
        tcPr.remove(shd)
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """Sets cell margins (padding) in dxa (1 pt = 20 dxa)."""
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
    """Sets borders for a single cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    # Remove existing borders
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
    """Creates a full-width colored header bar table for sections."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    
    cell = tbl.cell(0, 0)
    cell.width = Cm(18.0)
    set_cell_background(cell, "CD5872")
    set_cell_margins(cell, top=80, bottom=80, left=140, right=140)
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
    
    # Small spacing after table
    p_spacer = doc.add_paragraph()
    p_spacer.paragraph_format.space_before = Pt(0)
    p_spacer.paragraph_format.space_after = Pt(4)
    p_spacer.paragraph_format.line_spacing = Pt(2)
    return tbl

def build_template_docx(output_path):
    doc = docx.Document()
    
    # Page setup: A4 with 1.5 cm side margins, 1.0 cm top, 1.2 cm bottom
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
    
    # --- 1. Header Banner ---
    banner_path = os.path.abspath("assets/header_banner.png")
    p_banner = doc.add_paragraph()
    p_banner.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_banner.paragraph_format.space_before = Pt(0)
    p_banner.paragraph_format.space_after = Pt(6)
    run_banner = p_banner.add_run()
    run_banner.add_picture(banner_path, width=usable_width)
    
    # --- 2. Identificação Section ---
    create_section_header_bar(doc, "Identificação")
    
    # Patient Table (3 rows x 3 cols)
    tbl_patient = doc.add_table(rows=3, cols=3)
    tbl_patient.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl_patient.autofit = False
    
    col_w = Cm(6.0)
    border_subtle = {'val': 'single', 'sz': '4', 'color': 'E2E8F0'}
    
    patient_fields = [
        [("Paciente:", "{{PACIENTE}}"), ("Espécie:", "{{ESPECIE}}"), ("Raça:", "{{RACA}}")],
        [("Sexo:", "{{SEXO}}"), ("Idade:", "{{IDADE}}"), ("Responsável:", "{{RESPONSAVEL}}")],
        [("Data:", "{{DATA}}"), ("Solicitante:", "{{SOLICITANTE}}"), ("Clínica/Hospital:", "{{CLINICA}}")]
    ]
    
    for r_idx, row in enumerate(tbl_patient.rows):
        for c_idx, cell in enumerate(row.cells):
            cell.width = col_w
            set_cell_background(cell, "FCF8F7")
            set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
            
            # Subtle cell borders
            top_b = border_subtle if r_idx > 0 else border_subtle
            bot_b = border_subtle
            left_b = border_subtle if c_idx > 0 else border_subtle
            right_b = border_subtle
            set_cell_borders(cell, top=top_b, bottom=bot_b, left=left_b, right=right_b)
            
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
            
    # Spacer
    p_sp = doc.add_paragraph()
    p_sp.paragraph_format.space_before = Pt(0)
    p_sp.paragraph_format.space_after = Pt(6)
    p_sp.paragraph_format.line_spacing = Pt(3)
    
    # --- 3. Relatório Ultrassonográfico Abdominal ---
    create_section_header_bar(doc, "Relatório Ultrassonográfico Abdominal")
    
    organs = [
        ("Fígado:", "{{FIGADO}}"),
        ("Vesícula biliar:", "{{VESICULA_BILIAR}}"),
        ("Baço:", "{{BACO}}"),
        ("Estômago:", "{{ESTOMAGO}}"),
        ("Alças Intestinais:", "{{ALCAS_INTESTINAIS}}"),
        ("Rins:", "{{RINS}}"),
        ("Vesícula Urinária:", "{{VESICULA_URINARIA}}"),
        ("Adrenais:", "{{ADRENAIS}}"),
        ("Pâncreas:", "{{PANCREAS}}"),
        ("Útero e Ovários:", "{{UTERO_OVARIOS}}"),
        ("Linfonodos:", "{{LINFONODOS}}"),
        ("Cavidade Peritoneal / Líquido Livre:", "{{CAVIDADE_PERITONEAL}}"),
        ("Outros Achados / Cavidade Torácica:", "{{OUTROS_ACHADOS}}")
    ]
    
    for title, placeholder in organs:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(1)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        
        run_title = p.add_run(title + " ")
        run_title.font.name = "Arial"
        run_title.font.size = Pt(9.5)
        run_title.font.bold = True
        run_title.font.color.rgb = RGBColor(30, 41, 59)
        
        run_body = p.add_run(placeholder)
        run_body.font.name = "Arial"
        run_body.font.size = Pt(9.5)
        run_body.font.color.rgb = RGBColor(51, 65, 85)
        
    # Spacer
    p_sp2 = doc.add_paragraph()
    p_sp2.paragraph_format.space_before = Pt(0)
    p_sp2.paragraph_format.space_after = Pt(6)
    p_sp2.paragraph_format.line_spacing = Pt(3)
    
    # --- 4. Impressão Diagnóstica ---
    create_section_header_bar(doc, "Impressão Diagnóstica")
    
    diag_items = [
        "{{IMPRESSAO_DIAGNOSTICA_1}}",
        "{{IMPRESSAO_DIAGNOSTICA_2}}",
        "{{IMPRESSAO_DIAGNOSTICA_3}}"
    ]
    
    for item in diag_items:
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
        
        run_txt = p.add_run(item)
        run_txt.font.name = "Arial"
        run_txt.font.size = Pt(9.5)
        run_txt.font.color.rgb = RGBColor(30, 41, 59)
        
    # --- 5. Medical Disclaimer ---
    p_disc = doc.add_paragraph()
    p_disc.paragraph_format.space_before = Pt(10)
    p_disc.paragraph_format.space_after = Pt(14)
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
    
    # --- 6. Signature Area (Clean blank line, NO electronic signature stamp) ---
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
    
    # --- 7. Footer Banner ---
    footer_path = os.path.abspath("assets/footer_banner.png")
    p_footer = doc.add_paragraph()
    p_footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_footer.paragraph_format.space_before = Pt(4)
    p_footer.paragraph_format.space_after = Pt(0)
    run_foot = p_footer.add_run()
    run_foot.add_picture(footer_path, width=usable_width)
    
    doc.save(output_path)
    print(f"Successfully generated: {output_path}")

if __name__ == "__main__":
    os.makedirs("assets", exist_ok=True)
    build_template_docx("assets/template_oficial_duda.docx")
