// DUDA Medicina Veterinária Diagnóstica - Escriba Clínico Web App
let currentDados = null;
let currentDocxFile = "";
let currentPdfFile = "";
let currentPreviewFile = "";
let activeTaskId = null;
let progressInterval = null;

// Audio context helper to convert any browser-supported audio to 16kHz Mono WAV
async function convertAudioToWav(file) {
    try {
        const arrayBuffer = await file.arrayBuffer();
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        const audioCtx = new AudioContextClass();
        const decodedBuffer = await audioCtx.decodeAudioData(arrayBuffer);
        
        const targetSampleRate = 16000;
        const numChannels = 1;
        
        // OfflineAudioContext for clean resampling to 16kHz mono
        const offlineCtx = new OfflineAudioContext(
            numChannels,
            Math.ceil(decodedBuffer.duration * targetSampleRate),
            targetSampleRate
        );
        
        const source = offlineCtx.createBufferSource();
        source.buffer = decodedBuffer;
        source.connect(offlineCtx.destination);
        source.start(0);
        
        const renderedBuffer = await offlineCtx.startRendering();
        const pcmData = renderedBuffer.getChannelData(0);
        
        // Encode PCM float32 to 16-bit WAV
        const wavBuffer = encodeWAV(pcmData, targetSampleRate);
        return new File([wavBuffer], file.name.replace(/\.[^/.]+$/, "") + ".wav", { type: "audio/wav" });
    } catch (e) {
        console.warn("Client-side WAV conversion skipped/failed, sending original audio file:", e);
        return file;
    }
}

function encodeWAV(samples, sampleRate) {
    const buffer = new ArrayBuffer(44 + samples.length * 2);
    const view = new DataView(buffer);
    
    function writeString(view, offset, string) {
        for (let i = 0; i < string.length; i++) {
            view.setUint8(offset + i, string.charCodeAt(i));
        }
    }
    
    /* RIFF identifier */
    writeString(view, 0, 'RIFF');
    /* file length */
    view.setUint32(4, 36 + samples.length * 2, true);
    /* RIFF type */
    writeString(view, 8, 'WAVE');
    /* format chunk identifier */
    writeString(view, 12, 'fmt ');
    /* format chunk length */
    view.setUint32(16, 16, true);
    /* sample format (raw) */
    view.setUint16(20, 1, true);
    /* channel count (mono) */
    view.setUint16(22, 1, true);
    /* sample rate */
    view.setUint32(24, sampleRate, true);
    /* byte rate (sample rate * block align) */
    view.setUint32(28, sampleRate * 2, true);
    /* block align (channel count * bytes per sample) */
    view.setUint16(32, 2, true);
    /* bits per sample */
    view.setUint16(34, 16, true);
    /* data chunk identifier */
    writeString(view, 36, 'data');
    /* data chunk length */
    view.setUint32(40, samples.length * 2, true);
    
    // Write PCM 16-bit
    let offset = 44;
    for (let i = 0; i < samples.length; i++, offset += 2) {
        const s = Math.max(-1, Math.min(1, samples[i]));
        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
    }
    return buffer;
}

document.addEventListener("DOMContentLoaded", () => {
    setupUploadZone();
    setupTabs();
    setupActions();
    loadHistorico();
});

// Setup drag and drop upload
function setupUploadZone() {
    const dropZone = document.getElementById("dropZone");
    const audioInput = document.getElementById("audioInput");
    const audioPreviewBox = document.getElementById("audioPreviewBox");
    const audioPlayer = document.getElementById("audioPlayer");
    const audioFileName = document.getElementById("audioFileName");
    const btnStartTranscription = document.getElementById("btnStartTranscription");

    let selectedFile = null;

    dropZone.addEventListener("click", () => audioInput.click());

    dropZone.addEventListener("dragover", (e) => {
        e.preventDefault();
        dropZone.classList.add("drag-over");
    });

    dropZone.addEventListener("dragleave", () => {
        dropZone.classList.remove("drag-over");
    });

    dropZone.addEventListener("drop", (e) => {
        e.preventDefault();
        dropZone.classList.remove("drag-over");
        if (e.dataTransfer.files.length > 0) {
            handleFileSelect(e.dataTransfer.files[0]);
        }
    });

    audioInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            handleFileSelect(e.target.files[0]);
        }
    });

    function handleFileSelect(file) {
        selectedFile = file;
        audioFileName.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
        audioPlayer.src = URL.createObjectURL(file);
        audioPreviewBox.style.display = "inline-flex";
    }

    btnStartTranscription.addEventListener("click", async (e) => {
        e.stopPropagation();
        if (!selectedFile) return;

        showProgressCard(true);
        updateProgress(5, "Convertendo áudio via Web Audio API...", 1);

        const uploadFile = await convertAudioToWav(selectedFile);
        updateProgress(15, "Enviando áudio para o servidor...", 1);

        const formData = new FormData();
        formData.append("audio", uploadFile, uploadFile.name);

        try {
            const resp = await fetch("/api/upload-audio", {
                method: "POST",
                body: formData
            });
            const data = await resp.json();
            if (data.task_id) {
                activeTaskId = data.task_id;
                startPollingProgress(data.task_id);
            } else {
                alert("Erro ao iniciar transcrição: " + (data.error || "Desconhecido"));
            }
        } catch (err) {
            alert("Erro de conexão ao enviar áudio: " + err.message);
        }
    });
}

function showProgressCard(visible) {
    const card = document.getElementById("progressCard");
    card.style.display = visible ? "block" : "none";
}

function updateProgress(percent, stageText, currentStepNum) {
    const fill = document.getElementById("progressFill");
    const label = document.getElementById("progressLabel");
    fill.style.width = `${percent}%`;
    label.innerHTML = `<span>⏳</span> ${stageText}`;

    // Update stepper
    for (let i = 1; i <= 4; i++) {
        const stepEl = document.getElementById(`step-${i}`);
        if (i < currentStepNum) {
            stepEl.className = "step-item completed";
        } else if (i === currentStepNum) {
            stepEl.className = "step-item active";
        } else {
            stepEl.className = "step-item";
        }
    }
}

function startPollingProgress(taskId) {
    if (progressInterval) clearInterval(progressInterval);

    progressInterval = setInterval(async () => {
        try {
            const resp = await fetch(`/api/progress?id=${taskId}`);
            const data = await resp.json();

            let step = 2;
            if (data.progress >= 70) step = 3;
            if (data.progress >= 95) step = 4;

            updateProgress(data.progress || 20, data.stage || "Processando...", step);

            if (data.status === "completed") {
                clearInterval(progressInterval);
                updateProgress(100, "Laudo finalizado com sucesso!", 4);
                renderResults(data);
            } else if (data.status === "error") {
                clearInterval(progressInterval);
                alert("Erro no processamento: " + (data.error || data.stage));
            }
        } catch (err) {
            console.error("Erro no polling de progresso:", err);
        }
    }, 600);
}

function setupTabs() {
    const tabs = document.querySelectorAll(".tab-btn");
    tabs.forEach(tab => {
        tab.addEventListener("click", () => {
            tabs.forEach(t => t.classList.remove("active"));
            tab.classList.add("active");

            const target = tab.getAttribute("data-tab");
            document.querySelectorAll(".tab-pane").forEach(pane => {
                pane.style.display = pane.id === target ? "block" : "none";
            });
        });
    });
}

function renderResults(data) {
    currentDados = data.dados;
    currentDocxFile = data.docx_file;
    currentPdfFile = data.pdf_file;
    currentPreviewFile = data.preview_file;

    document.getElementById("resultsCard").style.display = "block";
    document.getElementById("actionBar").style.display = "flex";

    // Preenche campos de identificação
    document.getElementById("inputPaciente").value = currentDados.paciente || "";
    document.getElementById("inputEspecie").value = currentDados.especie || "";
    document.getElementById("inputRaca").value = currentDados.raca || "";
    document.getElementById("inputSexo").value = currentDados.sexo || "";
    document.getElementById("inputIdade").value = currentDados.idade || "";
    document.getElementById("inputResponsavel").value = currentDados.responsavel || "";
    document.getElementById("inputData").value = currentDados.data || "";
    document.getElementById("inputSolicitante").value = currentDados.solicitante || "";
    document.getElementById("inputClinica").value = currentDados.clinica || "";

    // Renderiza órgãos
    renderOrgansList(currentDados.orgaos || []);

    // Renderiza conclusões
    renderConclusionsList(currentDados.conclusoes || []);

    // Preenche transcrição bruta
    document.getElementById("rawTranscriptText").value = data.transcript || "";

    // Atualiza prévia da imagem do laudo
    updatePreviewImage(currentPreviewFile);

    // Atualiza links dos botões de download
    updateDownloadButtons(currentDocxFile, currentPdfFile);

    // Scroll suave até os resultados
    document.getElementById("resultsCard").scrollIntoView({ behavior: "smooth" });
}

function renderOrgansList(orgaos) {
    const container = document.getElementById("organsListContainer");
    container.innerHTML = "";

    orgaos.forEach(([nome, desc], index) => {
        const isPending = desc.includes("[PENDENTE");
        const card = document.createElement("div");
        card.className = `organ-card ${isPending ? "pending" : ""}`;
        card.id = `organ-card-${index}`;

        card.innerHTML = `
            <div class="organ-card-header">
                <span class="organ-name">${nome}</span>
                <span class="organ-badge ${isPending ? "badge-pending" : "badge-described"}">
                    ${isPending ? "⚠️ Pendente Dra. Nara" : "✓ Preenchido"}
                </span>
            </div>
            <textarea class="organ-textarea" id="organ-desc-${index}" rows="2">${desc}</textarea>
            <div class="organ-quick-actions">
                <button type="button" class="btn-small" onclick="setOrganNormal(${index})">Marcar sem alterações</button>
                <button type="button" class="btn-small" onclick="clearOrgan(${index})">Limpar</button>
            </div>
        `;
        container.appendChild(card);
    });
}

window.setOrganNormal = function(index) {
    const textarea = document.getElementById(`organ-desc-${index}`);
    if (textarea) {
        textarea.value = "Sem alterações ultrassonográficas detectáveis no presente estudo.";
        const card = document.getElementById(`organ-card-${index}`);
        if (card) {
            card.classList.remove("pending");
            const badge = card.querySelector(".organ-badge");
            badge.className = "organ-badge badge-described";
            badge.textContent = "✓ Preenchido";
        }
    }
};

window.clearOrgan = function(index) {
    const textarea = document.getElementById(`organ-desc-${index}`);
    if (textarea) textarea.value = "";
};

function renderConclusionsList(conclusoes) {
    const container = document.getElementById("conclusionsListContainer");
    container.innerHTML = "";

    conclusoes.forEach((item, index) => {
        const div = document.createElement("div");
        div.className = "conclusion-item";
        div.id = `conclusion-item-${index}`;
        div.innerHTML = `
            <span style="color: var(--primary); font-weight: bold; font-size: 1.1rem;">*</span>
            <input type="text" class="form-input conclusion-input" value="${item}">
            <button type="button" class="btn-remove" onclick="removeConclusion(${index})">✕</button>
        `;
        container.appendChild(div);
    });
}

window.removeConclusion = function(index) {
    const el = document.getElementById(`conclusion-item-${index}`);
    if (el) el.remove();
};

window.addConclusion = function() {
    const container = document.getElementById("conclusionsListContainer");
    const count = container.children.length;
    const div = document.createElement("div");
    div.className = "conclusion-item";
    div.id = `conclusion-item-${count}`;
    div.innerHTML = `
        <span style="color: var(--primary); font-weight: bold; font-size: 1.1rem;">*</span>
        <input type="text" class="form-input conclusion-input" placeholder="Novo tópico de conclusão ou diagnóstico diferencial...">
        <button type="button" class="btn-remove" onclick="removeConclusion(${count})">✕</button>
    `;
    container.appendChild(div);
};

function collectFormData() {
    const dados = {
        paciente: document.getElementById("inputPaciente").value.trim(),
        especie: document.getElementById("inputEspecie").value.trim(),
        raca: document.getElementById("inputRaca").value.trim(),
        sexo: document.getElementById("inputSexo").value.trim(),
        idade: document.getElementById("inputIdade").value.trim(),
        responsavel: document.getElementById("inputResponsavel").value.trim(),
        data: document.getElementById("inputData").value.trim(),
        solicitante: document.getElementById("inputSolicitante").value.trim(),
        clinica: document.getElementById("inputClinica").value.trim(),
        orgaos: [],
        conclusoes: []
    };

    const organCards = document.querySelectorAll(".organ-card");
    organCards.forEach((card, index) => {
        const name = card.querySelector(".organ-name").textContent;
        const desc = document.getElementById(`organ-desc-${index}`).value.trim();
        dados.orgaos.push([name, desc]);
    });

    const conclusionInputs = document.querySelectorAll(".conclusion-input");
    conclusionInputs.forEach(input => {
        const val = input.value.trim();
        if (val) dados.conclusoes.push(val);
    });

    return dados;
}

function updateDownloadButtons(docxFile, pdfFile) {
    const btnDocx = document.getElementById("btnDownloadDocx");
    const btnPdf = document.getElementById("btnDownloadPdf");

    btnDocx.href = `/api/download/docx/${docxFile}`;
    btnPdf.href = `/api/download/pdf/${pdfFile}`;
}

function updatePreviewImage(previewFile) {
    const img = document.getElementById("previewDocImage");
    if (previewFile) {
        img.src = `/api/preview/${previewFile}?t=${Date.now()}`;
        img.style.display = "block";
    }
}

function setupActions() {
    // Regenerar documentos
    document.getElementById("btnRegenerate").addEventListener("click", async () => {
        const dados = collectFormData();
        const btn = document.getElementById("btnRegenerate");
        const originalText = btn.innerHTML;
        btn.innerHTML = "⏳ Atualizando...";
        btn.disabled = true;

        try {
            const resp = await fetch("/api/gerar-documentos", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ dados })
            });
            const res = await resp.json();
            if (res.status === "success") {
                currentDocxFile = res.docx_file;
                currentPdfFile = res.pdf_file;
                currentPreviewFile = res.preview_file;
                updateDownloadButtons(currentDocxFile, currentPdfFile);
                updatePreviewImage(currentPreviewFile);
                loadHistorico();
                alert("Documentos .docx e .pdf atualizados com sucesso!");
            }
        } catch (e) {
            alert("Erro ao regenerar: " + e.message);
        } finally {
            btn.innerHTML = originalText;
            btn.disabled = false;
        }
    });

    // Reprocessar texto manual
    document.getElementById("btnReparseText").addEventListener("click", async () => {
        const texto = document.getElementById("rawTranscriptText").value;
        try {
            const resp = await fetch("/api/parse-text", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ texto })
            });
            const data = await resp.json();
            if (data.dados) {
                renderResults({
                    dados: data.dados,
                    transcript: texto,
                    docx_file: currentDocxFile,
                    pdf_file: currentPdfFile,
                    preview_file: currentPreviewFile
                });
            }
        } catch (e) {
            alert("Erro ao reprocessar texto: " + e.message);
        }
    });

    // Carregar exemplos de demonstração
    document.getElementById("btnExemploCookie").addEventListener("click", () => carregarExemplo("cookie"));
    document.getElementById("btnExemploThor").addEventListener("click", () => carregarExemplo("thor"));

    // Modal de histórico
    const modal = document.getElementById("historyModal");
    document.getElementById("btnOpenHistory").addEventListener("click", () => {
        modal.style.display = "flex";
        loadHistorico();
    });
    document.getElementById("btnCloseHistory").addEventListener("click", () => {
        modal.style.display = "none";
    });
    modal.addEventListener("click", (e) => {
        if (e.target === modal) modal.style.display = "none";
    });
}

async function carregarExemplo(tipo) {
    showProgressCard(true);
    updateProgress(50, `Carregando caso clínico demonstrativo (${tipo.toUpperCase()})...`, 3);

    try {
        const resp = await fetch("/api/carregar-exemplo", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ exemplo: tipo })
        });
        const res = await resp.json();
        
        // Gera os arquivos para o exemplo
        const genResp = await fetch("/api/gerar-documentos", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ dados: res.dados })
        });
        const genRes = await genResp.json();

        updateProgress(100, "Caso demonstrativo carregado e gerado!", 4);
        renderResults({
            dados: res.dados,
            transcript: `[Exemplo Demonstrativo Clínico Oficial - Paciente ${res.dados.paciente}]`,
            docx_file: genRes.docx_file,
            pdf_file: genRes.pdf_file,
            preview_file: genRes.preview_file
        });
    } catch (e) {
        alert("Erro ao carregar exemplo: " + e.message);
    }
}

async function loadHistorico() {
    try {
        const resp = await fetch("/api/historico");
        const data = await resp.json();
        const tbody = document.getElementById("historyTableBody");
        tbody.innerHTML = "";

        if (!data.laudos || data.laudos.length === 0) {
            tbody.innerHTML = `<tr><td colspan="4" style="text-align: center; color: var(--text-muted);">Nenhum laudo encontrado em laudos_gerados/</td></tr>`;
            return;
        }

        data.laudos.forEach(item => {
            const tr = document.createElement("tr");
            const isDocx = item.tipo === "docx";
            const downloadUrl = `/api/download/${item.tipo}/${item.nome}`;
            tr.innerHTML = `
                <td>
                    <span style="font-weight: 600; color: ${isDocx ? '#1e3a8a' : '#CD5872'};">
                        ${isDocx ? '📘 DOCX' : '📄 PDF'}
                    </span>
                    <span style="margin-left: 6px;">${item.nome}</span>
                </td>
                <td>${item.modificado}</td>
                <td>${item.tamanho_kb} KB</td>
                <td>
                    <a href="${downloadUrl}" class="btn-small" style="text-decoration: none; color: inherit;" download>
                        ⬇ Baixar
                    </a>
                </td>
            `;
            tbody.appendChild(tr);
        });
    } catch (e) {
        console.warn("Erro ao carregar histórico:", e);
    }
}
