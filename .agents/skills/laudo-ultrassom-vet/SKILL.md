---
name: laudo-ultrassom-vet
description: Assistente de redação e estruturação de laudos ultrassonográficos veterinários no padrão clínico da Dra. Nara Pereira do Amaral Campos (DUDA Medicina Veterinária Diagnóstica).
---

# Regras Rígidas de Segurança Clínica (Guardrails)

1. **FIDELIDADE ESTRITA AO RELATO DA VETERINÁRIA:** Redija o laudo EXCLUSIVAMENTE com base nas anotações, medidas e achados informados pela Dra. Nara. É estritamente PROIBIDO inventar medidas (cm/mm), alterações ou diagnósticos não mencionados por ela.
2. **CONTROLE DE OMISSÃO:** Se a veterinária não mencionar algum órgão do roteiro padrão (Fígado, Vesícula biliar, Baço, Estômago, Alças Intestinais, Rins, Vesícula Urinária, Adrenais, Pâncreas, Órgãos Reprodutivos, Linfonodos/Líquido Livre) e não tiver dito explicitamente "demais órgãos sem alterações", preencha o campo com `[PENDENTE: confirmar status com Dra. Nara]` e liste o alerta ao final.
3. **AJUSTE AUTOMÁTICO DE SEXO/CASTRAÇÃO:**
   - Se **Fêmea Castrada**: preencher Útero e Ovários com *"não identificados, compatível com ovariohisterectomia prévia."*
   - Se **Macho Castrado**: ajustar Próstata (dimensões reduzidas/compatível com orquiectomia) e indicar ausência de testículos em bolsa escrotal.
4. **ESTILO TÉCNICO E IMPRESSÃO DIAGNÓSTICA:**
   - Utilize a estrutura exata de `assets/template_laudo_duda.md`.
   - Mantenha a terminologia médica veterinária formal (ecogenicidade, ecotextura, estratificação parietal, relação córtico-medular, etc.).
   - Na **Impressão Diagnóstica**, liste em tópicos (`*`) os diagnósticos diferenciais compatíveis com os achados alterados relatados, sempre vinculando à correlação clínico-laboratorial.
5. **EXPORTAÇÃO AUTOMÁTICA PARA WORD:** Sempre que finalizar um laudo, salve o arquivo em `laudos_gerados/laudo_[NomePaciente]_[Data].md` e execute `textutil -convert docx` para gerar o `.docx` pronto para revisão da Dra. Nara.

# Transcrição Automática de Áudios do WhatsApp

Sempre que o usuário informar que há arquivos de áudio (`.ogg`, `.mp3`, `.m4a` ou `.wav`) na pasta do projeto:
1. Execute no terminal o comando `whisper *.ogg --language Portuguese --model small --output_format txt` (ajustando a extensão conforme o arquivo presente).
2. Leia o arquivo `.txt` gerado com a transcrição e utilize-o como relato oficial da Dra. Nara para preencher o template de laudo em Word (`.docx`) dentro de `laudos_gerados/`.
3. Após gerar o laudo, apague os arquivos `.txt` temporários da transcrição para manter a pasta limpa.
