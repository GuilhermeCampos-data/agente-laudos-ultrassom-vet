# 🩺 Agente Escriba Clínico para Laudos de Ultrassonografia Veterinária

![Status](https://shields.io)
![AI](https://shields.io)
![Audio](https://shields.io)
![Privacy](https://shields.io)

Assistente de Inteligência Artificial e pipeline local de transcrição de áudio desenvolvido para automatizar a redação e diagramação de laudos ultrassonográficos veterinários a partir de ditados clínicos rápidos.

## 🎯 O Problema Resolvido
Médicos-veterinários ultrassonografistas gastam horas após o expediente digitando laudos repetitivos e formatando documentos. A solução transforma áudios curtos gravados logo após o exame em documentos Word (`.docx`) estruturados com terminologia técnica padronizada, permitindo que o especialista foque apenas no atendimento clínico e na validação final.

## 🛡️ Arquitetura e Diferenciais Técnicos
- **Pipeline Offline de Áudio (OpenAI Whisper):** Transcrição local de áudios do WhatsApp (`.ogg`) sem envio de dados sensíveis de pacientes para servidores externos.
- **Guardrails Clínicos Anti-Alucinação:** O agente é estritamente proibido de inventar medidas (`cm`/`mm`), alterações ou diagnósticos não ditados pelo médico-veterinário.
- **Protocolo de Controle de Omissão:** Caso algum órgão obrigatório do protocolo abdominal não seja citado no ditado, o sistema sinaliza `[PENDENTE]` para confirmação antes da assinatura.
- **Ajuste Dinâmico de Espécie e Sexo:** Adaptação automática de estruturas reprodutivas (macho/fêmea, inteiro/castrado) e exportação nativa em `.docx`.

## 📂 Estrutura do Projeto
```text
Laudos_Vet/
├── .agents/skills/laudo-ultrassom-vet/
│   ├── SKILL.md                  # Regras clínicas, travas de segurança e fluxo Whisper
│   └── assets/
│       └── template_laudo_duda.md # Máscara estrutural do laudo ultrassonográfico
├── laudos_gerados/
│   └── laudo_ultrassom_thor.docx # Exemplo demonstrativo (paciente fictício)
├── .gitignore                    # Proteção LGPD contra upload de áudios e laudos reais
└── README.md                     # Documentação técnica do projeto
```

---
*Desenvolvido por **Guilherme Campos** — Analista de Dados & Especialista em Automação com IA.*
