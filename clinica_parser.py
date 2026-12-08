import re
from datetime import datetime

ORGAOS_PADRAO_FEMEA = [
    "Fígado",
    "Vesícula biliar",
    "Baço",
    "Estômago",
    "Alças Intestinais",
    "Rins",
    "Vesícula Urinária",
    "Adrenais",
    "Pâncreas",
    "Útero e Ovários",
    "Linfonodos",
    "Cavidade Peritoneal / Líquido Livre"
]

ORGAOS_PADRAO_MACHO = [
    "Fígado",
    "Vesícula biliar",
    "Baço",
    "Estômago",
    "Alças Intestinais",
    "Rins",
    "Vesícula Urinária",
    "Adrenais",
    "Pâncreas",
    "Próstata e Testículos",
    "Linfonodos",
    "Cavidade Peritoneal / Líquido Livre"
]

SYNONYMS_MAP = {
    "figado": "Fígado",
    "vesicula biliar": "Vesícula biliar",
    "vesicula": "Vesícula biliar",
    "baco": "Baço",
    "baço": "Baço",
    "estomago": "Estômago",
    "alcas intestinais": "Alças Intestinais",
    "alcas": "Alças Intestinais",
    "intestino": "Alças Intestinais",
    "intestinos": "Alças Intestinais",
    "trato gastrointestinal": "Alças Intestinais",
    "rins": "Rins",
    "rim": "Rins",
    "vesicula urinaria": "Vesícula Urinária",
    "bexiga": "Vesícula Urinária",
    "adrenais": "Adrenais",
    "adrenal": "Adrenais",
    "pancreas": "Pâncreas",
    "utero e ovarios": "Útero e Ovários",
    "utero": "Útero e Ovários",
    "ovarios": "Útero e Ovários",
    "prostata e testiculos": "Próstata e Testículos",
    "prostata": "Próstata e Testículos",
    "testiculos": "Próstata e Testículos",
    "linfonodos": "Linfonodos",
    "linfonodo": "Linfonodos",
    "linfonodomegalia": "Linfonodos",
    "cavidade peritoneal": "Cavidade Peritoneal / Líquido Livre",
    "liquido livre": "Cavidade Peritoneal / Líquido Livre",
    "ascite": "Cavidade Peritoneal / Líquido Livre",
    "cavidade toracica": "Cavidade Torácica / Outros Achados",
    "torax": "Cavidade Torácica / Outros Achados",
    "gestacao": "Avaliação Gestacional / Fetos",
    "fetos": "Avaliação Gestacional / Fetos",
    "vesicula gestacional": "Avaliação Gestacional / Fetos",
    "tireoide": "Região Cervical / Tireoide",
    "cervical": "Região Cervical / Tireoide",
    "globo ocular": "Avaliação Ocular",
    "olho": "Avaliação Ocular",
    "articulacao": "Musculoesquelético / Articulação",
    "tendao": "Musculoesquelético / Articulação",
    "efusao pleural": "Cavidade Torácica / Outros Achados"
}


def normalize_key(text):
    text = text.lower()
    text = re.sub(r'[áàãâä]', 'a', text)
    text = re.sub(r'[éèêë]', 'e', text)
    text = re.sub(r'[íìîï]', 'i', text)
    text = re.sub(r'[óòõôö]', 'o', text)
    text = re.sub(r'[úùûü]', 'u', text)
    text = re.sub(r'[ç]', 'c', text)
    text = re.sub(r'[^a-z0-9\s]', '', text)
    return text.strip()


def _limpar_e_pontuar(t):
    reps = [
        (r"\b([Nn])iki\b", r"\1ick"),
        (r"\b(gesta[cç][aã]o|fetos?|ves[ií]cula\s+gestacional|tire[oó]ide|globo\s+ocular)\b(?!\s*[:\-])", r". \1:"),
        (r"\beicogenecidade\b", "ecogenicidade"),
        (r"\bde\s+latação\b", "dilatação"),
        (r"\blama\s+bilhar\b", "lama biliar"),
        (r"\bsedimento\s+bilhar\b", "sedimento biliar"),
        (r"\bepato\s+diafragm[aá]tica\b", "hepatodiafragmática"),
        (r"\bao\s+veular\b", "alveolar"),
        (r"\b(f[ií]gado|ba[cç]o|est[oô]mago|rins|ves[ií]cula\s+urin[aá]ria|bexiga|adrenais|p[aâ]ncreas|linfonodos)\b(?!\s*[:\-])", r". \1:"),
        (r"\bepatomegalia\b", ". Fígado: Hepatomegalia"),
        (r"\bhepatomegalia\b", ". Fígado: Hepatomegalia"),
        (r"\bvisiculabiliar\b", ". Vesícula biliar:"),
        (r"\bvisicula\s*biliar\b", ". Vesícula biliar:"),
        (r"\bves[ií]cula\s+biliar\b(?!\s*[:\-])", ". Vesícula biliar:"),
        (r"\bespleno\s+megalia\b", ". Baço: Esplenomegalia"),
        (r"\besplenomegalia\b", ". Baço: Esplenomegalia"),
        (r"\b(artefatos\s+pulmonares)\b", ". Cavidade torácica: Artefatos pulmonares"),
    ]
    for p, r in reps:
        t = re.sub(p, r, t, flags=re.IGNORECASE)
    return t


def _san(obj):
    if isinstance(obj, str):
        return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]", "", obj)
    if isinstance(obj, list):
        return [_san(i) for i in obj]
    if isinstance(obj, tuple):
        return tuple(_san(i) for i in obj)
    if isinstance(obj, dict):
        return {k: _san(v) for k, v in obj.items()}
    return obj


def parse_transcricao_clinica(texto_transcricao, meta_override=None):
    if meta_override is None:
        meta_override = {}

    texto_transcricao = _limpar_e_pontuar(texto_transcricao)
    texto_norm = normalize_key(texto_transcricao)

    dados = {
        "paciente": meta_override.get("paciente", ""),
        "especie": meta_override.get("especie", "Canina"),
        "raca": meta_override.get("raca", ""),
        "sexo": meta_override.get("sexo", ""),
        "idade": meta_override.get("idade", ""),
        "responsavel": meta_override.get("responsavel", ""),
        "data": meta_override.get("data", datetime.now().strftime("%d/%m/%Y %H:%M")),
        "solicitante": meta_override.get("solicitante", "Dr(a). Clínico(a)"),
        "clinica": meta_override.get("clinica", "DUDA Medicina Veterinária Diagnóstica"),
        "orgaos": [],
        "conclusoes": [],
        "alertas": []
    }

    if not dados["paciente"]:
        m = re.search(r'(?:paciente|animal|nome)\s*[:\-]?\s*([A-Za-zÀ-ÖØ-öø-ÿ]+)', texto_transcricao, re.IGNORECASE)
        dados["paciente"] = m.group(1).capitalize() if m else "Paciente"

    if "felin" in texto_norm or "gato" in texto_norm or "gata" in texto_norm:
        dados["especie"] = "Felina"

    if not dados["raca"]:
        m_raca = re.search(r'(?:da\s+ra[cç]a|ra[cç]a)\s+([A-Za-zÀ-ÖØ-öø-ÿ\s]+?)(?=\s+(?:de\s+\d+|de\s+um|de\s+dois|de\s+tr[eê]s|de\s+quatro|de\s+cinco|de\s+seis|de\s+sete|de\s+oito|de\s+nove|de\s+dez|com\s+\d+|macho|f[eê]mea|da\s+respons|do\s+tutor|apresentou|,|\.|$))', texto_transcricao, re.IGNORECASE)
        dados["raca"] = m_raca.group(1).strip().title() if m_raca else "SRD / Mestiça"

    if not dados["idade"]:
        m_idade = re.search(r'(\d+|um|uma|dois|duas|tr[eê]s|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|quatorze|quinze)\s*(?:anos?|meses?)', texto_transcricao, re.IGNORECASE)
        if m_idade:
            dados["idade"] = m_idade.group(0).lower()

    if not dados["responsavel"]:
        m_resp = re.search(r'(?:respons[aá]vel|tutor(?:a)?|propriet[aá]ri[oa])\s*[:\-]?\s*(.+?)(?=\s+(?:macho|f[eê]mea|castrad|inteir|apresentou|solicitante|,|\.|$))', texto_transcricao, re.IGNORECASE)
        if m_resp:
            dados["responsavel"] = m_resp.group(1).strip(" ,.;:-").title()

    if not dados["sexo"]:
        if "femea" in texto_norm or "cadela" in texto_norm or "gata" in texto_norm:
            dados["sexo"] = "Fêmea Castrada" if "castrad" in texto_norm else "Fêmea Inteira"
        elif "macho" in texto_norm or "cao" in texto_norm or "gato" in texto_norm:
            dados["sexo"] = "Macho Castrado" if "castrad" in texto_norm else "Macho Inteiro"
        else:
            dados["sexo"] = "Fêmea Castrada"

    is_macho = "macho" in dados["sexo"].lower()
    is_castrado = "castrad" in dados["sexo"].lower()
    lista_orgaos_referencia = ORGAOS_PADRAO_MACHO if is_macho else ORGAOS_PADRAO_FEMEA

    orgaos_encontrados = {}
    conclusoes_encontradas = []
    demais_normais = bool(re.search(r'(demais|restante|outros?)(?:\s+[a-z]+){0,3}\s+(sem\s+alterac|norma|preservad)', texto_norm))

    keywords = sorted(list(SYNONYMS_MAP.keys()), key=len, reverse=True)
    regex_orgaos = r'(?:^|\.|\n)\s*([A-Za-zÀ-ÖØ-öø-ÿ\s/]+?)\s*:\s*(.*?)(?=(?:\.\s*[A-Za-zÀ-ÖØ-öø-ÿ\s/]+?\s*:)|$)'
    matches = re.findall(regex_orgaos, texto_transcricao, re.IGNORECASE | re.DOTALL)

    for nome_capturado, desc in matches:
        norm = normalize_key(nome_capturado)
        canonical = None
        for k in keywords:
            if k == norm or norm.startswith(k + " ") or norm.endswith(" " + k) or k in norm:
                canonical = SYNONYMS_MAP[k]
                break
        d_clean = re.sub(r"\s*\bobservados?\b\s*$", "", desc.strip(" .,;"), flags=re.IGNORECASE).strip(" .,;")
        if d_clean:
            d_clean = d_clean[:1].upper() + d_clean[1:] + "."
        if canonical and d_clean:
            if canonical in orgaos_encontrados:
                orgaos_encontrados[canonical] += " " + d_clean
            else:
                orgaos_encontrados[canonical] = d_clean

    m_concl = re.search(r'(?:impress[aã]o\s+diagn[oó]stica|conclus[aã]o|conclus[oõ]es)\s*[:\-]?\s*(.*)', texto_transcricao, re.IGNORECASE | re.DOTALL)
    if m_concl:
        for linha in m_concl.group(1).strip().split("\n"):
            linha_clean = re.sub(r'^[*\-•\d\.\s]+', '', linha).strip()
            if len(linha_clean) > 3 and not linha_clean.lower().startswith("a interpretacao"):
                conclusoes_encontradas.append(linha_clean)

    for orgao in lista_orgaos_referencia:
        if orgao in orgaos_encontrados:
            dados["orgaos"].append((orgao, orgaos_encontrados[orgao][:1].upper() + orgaos_encontrados[orgao][1:]))
        else:
            if "Útero" in orgao and is_castrado:
                dados["orgaos"].append((orgao, "Não identificados, compatível com ovariohisterectomia prévia."))
            elif "Próstata" in orgao and is_castrado:
                dados["orgaos"].append((orgao, "Dimensões reduzidas, compatível com orquiectomia prévia e ausência de testículos em bolsa escrotal."))
            elif demais_normais:
                dados["orgaos"].append((orgao, "Sem alterações ultrassonográficas detectáveis no presente estudo."))
            else:
                dados["alertas"].append(f"Órgão não citado: {orgao}")
                dados["orgaos"].append((orgao, "[PENDENTE: confirmar status com Dra. Nara]"))

    for extra_key in ["Avaliação Gestacional / Fetos", "Região Cervical / Tireoide", "Avaliação Ocular", "Musculoesquelético / Articulação"]:
        if extra_key in orgaos_encontrados:
            dados["orgaos"].append((extra_key, orgaos_encontrados[extra_key]))
    if "Cavidade Torácica / Outros Achados" in orgaos_encontrados:
        dados["orgaos"].append(("Outros Achados / Cavidade Torácica", orgaos_encontrados["Cavidade Torácica / Outros Achados"]))

    if conclusoes_encontradas:
        dados["conclusoes"] = conclusoes_encontradas
    else:
        for nome_orgao, desc in dados["orgaos"]:
            desc_lower = desc.lower()
            if "[pendente" not in desc_lower and any(term in desc_lower for term in [
                "megalia", "aumento", "espessad", "heterog", "neoplasia", "calculo",
                "cistolitiase", "efusao", "ascite", "alterac", "lama", "sedimento", "artefatos", "intersticial"
            ]):
                dados["conclusoes"].append(f"{nome_orgao}: {desc.rstrip('.')} — correlacionar com dados clínicos e laboratoriais.")
        if not dados["conclusoes"]:
            dados["conclusoes"].append("Exame ultrassonográfico dentro dos padrões de normalidade.")

    return _san(dados)
