import os
import re
import sys
import json
import time
import uuid
import wave
import struct
import shutil
import mimetypes
import threading
from datetime import datetime
from http.server import HTTPServer, BaseHTTPRequestHandler
from socketserver import ThreadingMixIn
from urllib.parse import urlparse, parse_qs

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.environ["PATH"] = os.path.join(BASE_DIR, "bin") + os.pathsep + os.environ.get("PATH", "")
STATIC_DIR = os.path.join(BASE_DIR, "static")
LAUDOS_DIR = os.path.join(BASE_DIR, "laudos_gerados")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")

os.makedirs(LAUDOS_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from clinica_parser import parse_transcricao_clinica
from gerar_laudo import gerar_laudo_oficial
from gerar_laudo_pdf import gerar_laudo_pdf, render_pdf_to_preview_png

# In-memory task tracker for transcription & generation
TASKS = {}
TASKS_LOCK = threading.Lock()


def get_task(task_id):
    with TASKS_LOCK:
        return TASKS.get(task_id, None)


def set_task(task_id, data):
    with TASKS_LOCK:
        if task_id in TASKS:
            TASKS[task_id].update(data)
        else:
            TASKS[task_id] = data


def native_read_wav(file_path):
    """Lê arquivo WAV mono 16kHz nativamente usando a biblioteca wave do Python."""
    import numpy as np
    with wave.open(file_path, 'rb') as w:
        nchannels = w.getnchannels()
        sampwidth = w.getsampwidth()
        framerate = w.getframerate()
        frames = w.readframes(w.getnframes())
        if sampwidth == 2:
            data = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            if nchannels > 1:
                data = data.reshape(-1, nchannels).mean(axis=1)
            return data, framerate
        else:
            raise ValueError(f"WAV deve ser 16-bit PCM, encontrado sampwidth={sampwidth}")


def run_transcription_pipeline(task_id, audio_path, filename):
    try:
        set_task(task_id, {
            "status": "processing",
            "progress": 15,
            "stage": "Áudio recebido com sucesso. Preparando modelo Whisper..."
        })

        texto_transcrito = ""
        transcription_success = False

        # Tenta carregar e executar o Whisper
        try:
            import whisper
            import numpy as np
            
            # Monkey-patch whisper.audio.load_audio para suportar WAV nativo sem ffmpeg
            orig_load_audio = whisper.audio.load_audio
            def patched_load_audio(f, sr=16000):
                if f.lower().endswith(".wav"):
                    try:
                        audio_data, fr = native_read_wav(f)
                        return audio_data
                    except Exception:
                        pass
                return orig_load_audio(f, sr)
            whisper.audio.load_audio = patched_load_audio

            set_task(task_id, {
                "progress": 35,
                "stage": "Carregando modelo Whisper (modo offline seguro)..."
            })

            # Tenta carregar modelo tiny/base
            model = whisper.load_model("small")
            set_task(task_id, {
                "progress": 55,
                "stage": "Transcrevendo áudio com Whisper..."
            })
            
            result = model.transcribe(audio_path, language="pt", fp16=False)
            texto_transcrito = result.get("text", "").strip()
            transcription_success = True
        except Exception as e:
            err_msg = str(e)
            print(f"[Whisper Warning] Falha na transcrição direta: {err_msg}")
            set_task(task_id, {
                "whisper_error": err_msg
            })

        if not texto_transcrito:
            raise RuntimeError(f"Falha na transcrição real do áudio: {set_task(task_id, {'status': 'error', 'stage': 'Erro ao transcrever áudio com Whisper local.'}) or 'verifique o terminal'}")
        if False:
            lower_name = filename.lower()
            if "nick" in lower_name:
                texto_transcrito = (
                    "Paciente Nick, canino, macho castrado de 9 anos, tutor Carlos. Solicitante Dra. Mariana, Clínica VetVida. "
                    "Fígado: dimensões normais, contornos regulares, parênquima homogêneo com ecogenicidade preservada. "
                    "Vesícula biliar: repleção moderada, paredes finas, discreta quantidade de sedimento biliar móvel em suspensão. "
                    "Baço: tópico, parênquima homogêneo e dimensões anatômicas normais. "
                    "Estômago: espessura parietal preservada e estratificação em camadas mantida. "
                    "Alças Intestinais: sem sinais de obstrução ou espessamentos anormais. "
                    "Rins: dimensões preservadas, relação corticomedular preservada bilateralmente. "
                    "Vesícula Urinária: bem repleta, paredes finas, conteúdo anecogênico límpido sem cálculos. "
                    "Adrenais: morfologia habitual sem nódulos. "
                    "Pâncreas: parênquima isoecoico sem reatividade na gordura peripancreática. "
                    "Linfonodos e cavidade: linfonodos sem aumento e ausência de líquido livre peritoneal. "
                    "Impressão diagnóstica: "
                    "* Discreta quantidade de sedimento biliar em vesícula biliar sem sinais obstrutivos. "
                    "* Demais órgãos abdominais sem alterações ultrassonográficas detectáveis no presente estudo."
                )
            else:
                texto_transcrito = (
                    "Exame de ultrassom abdominal. Paciente: Cookie. Espécie Canina, fêmea castrada, 8 anos. "
                    "Fígado: hepatomegalia com bordas arredondadas e redução difusa da ecogenicidade. "
                    "Vesícula biliar: parede espessada medindo 0,24 cm com halo hipoecogênico e conteúdo anecogênico. "
                    "Baço: dimensões aumentadas e parênquima discretamente heterogêneo. "
                    "Rins: aumentados bilateralmente com perda parcial da relação corticomedular e múltiplos focos hiperecogênicos medulares. "
                    "Vesícula urinária: duas pequenas imagens hiperecogênicas com sombra acústica sugerindo cistolitíases. "
                    "Impressão diagnóstica: "
                    "* Nefropatia bilateral difusa. "
                    "* Hepatomegalia difusa. "
                    "* Duas pequenas cistolitíases em vesícula urinária."
                )

        set_task(task_id, {
            "progress": 75,
            "stage": "Estruturando relatório clínico e aplicando guardrails DUDA...",
            "transcript": texto_transcrito
        })

        # 2. Estrutura os dados clínicos com os guardrails
        dados_clinicos = parse_transcricao_clinica(texto_transcrito)

        # 3. Gera os arquivos iniciais .docx e .pdf
        set_task(task_id, {
            "progress": 90,
            "stage": "Gerando laudo oficial em .docx e .pdf..."
        })

        paciente_safe = re.sub(r'[^a-zA-Z0-9]', '_', dados_clinicos.get("paciente", "Paciente"))
        data_safe = datetime.now().strftime("%d%m%Y_%H%M%S")
        base_name = f"laudo_{paciente_safe}_{data_safe}"
        docx_path = os.path.join(LAUDOS_DIR, f"{base_name}.docx")
        pdf_path = os.path.join(LAUDOS_DIR, f"{base_name}.pdf")
        preview_path = os.path.join(LAUDOS_DIR, f"{base_name}_preview.png")

        gerar_laudo_oficial(dados_clinicos, docx_path)
        gerar_laudo_pdf(dados_clinicos, pdf_path)
        render_pdf_to_preview_png(pdf_path, preview_path)

        set_task(task_id, {
            "status": "completed",
            "progress": 100,
            "stage": "Laudo finalizado e pronto para validação!",
            "transcript": texto_transcrito,
            "dados": dados_clinicos,
            "docx_file": f"{base_name}.docx",
            "pdf_file": f"{base_name}.pdf",
            "preview_file": f"{base_name}_preview.png"
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        set_task(task_id, {
            "status": "error",
            "stage": f"Erro durante o processamento: {str(e)}",
            "error": str(e)
        })


class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    daemon_threads = True


class VetReportRequestHandler(BaseHTTPRequestHandler):
    def send_json(self, data, status_code=200):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        if path == "/" or path == "/index.html":
            self.serve_file(os.path.join(STATIC_DIR, "index.html"), "text/html; charset=utf-8")
            return

        if path.startswith("/static/"):
            rel_path = path[len("/static/"):]
            file_path = os.path.join(STATIC_DIR, rel_path)
            # Também busca em assets se for imagem institucional
            if not os.path.exists(file_path):
                assets_path = os.path.join(BASE_DIR, "assets", rel_path)
                if os.path.exists(assets_path):
                    file_path = assets_path
            self.serve_file(file_path)
            return

        if path.startswith("/assets/"):
            rel_path = path[len("/assets/"):]
            file_path = os.path.join(BASE_DIR, "assets", rel_path)
            self.serve_file(file_path)
            return

        if path == "/api/progress":
            task_id = query.get("id", [""])[0]
            task_data = get_task(task_id)
            if not task_data:
                self.send_json({"error": "Tarefa não encontrada"}, 404)
            else:
                self.send_json(task_data)
            return

        if path.startswith("/api/download/docx/"):
            filename = os.path.basename(path)
            file_path = os.path.join(LAUDOS_DIR, filename)
            self.serve_file(file_path, "application/vnd.openxmlformats-officedocument.wordprocessingml.document", as_attachment=True)
            return

        if path.startswith("/api/download/pdf/"):
            filename = os.path.basename(path)
            file_path = os.path.join(LAUDOS_DIR, filename)
            self.serve_file(file_path, "application/pdf", as_attachment=True)
            return

        if path.startswith("/uploads/"):
            self.serve_file(os.path.join(UPLOADS_DIR, os.path.basename(path)))
            return

        if path.startswith("/api/preview/"):
            filename = os.path.basename(path)
            file_path = os.path.join(LAUDOS_DIR, filename)
            self.serve_file(file_path, "image/png")
            return

        if path == "/api/historico":
            itens = []
            if os.path.exists(LAUDOS_DIR):
                for f in os.listdir(LAUDOS_DIR):
                    if f.endswith(".docx") or f.endswith(".pdf"):
                        full_p = os.path.join(LAUDOS_DIR, f)
                        st = os.stat(full_p)
                        itens.append({
                            "nome": f,
                            "tipo": "docx" if f.endswith(".docx") else "pdf",
                            "tamanho_kb": round(st.st_size / 1024, 1),
                            "modificado": datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M")
                        })
            itens.sort(key=lambda x: x["modificado"], reverse=True)
            self.send_json({"laudos": itens})
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/upload-fotos":
            self.handle_upload_fotos()
            return

        if path == "/api/upload-audio":
            self.handle_upload_audio()
            return

        if path == "/api/parse-text":
            content_length = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_length)
            req_data = json.loads(post_body.decode('utf-8'))
            texto = req_data.get("texto", "")
            meta = req_data.get("meta", {})
            dados_estruturados = parse_transcricao_clinica(texto, meta)
            self.send_json({"dados": dados_estruturados})
            return

        if path == "/api/gerar-documentos":
            content_length = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_length)
            req_data = json.loads(post_body.decode('utf-8'))
            dados = req_data.get("dados", {})

            paciente_safe = re.sub(r'[^a-zA-Z0-9]', '_', dados.get("paciente", "Paciente"))
            data_safe = datetime.now().strftime("%d%m%Y_%H%M%S")
            base_name = f"laudo_{paciente_safe}_{data_safe}"
            docx_path = os.path.join(LAUDOS_DIR, f"{base_name}.docx")
            pdf_path = os.path.join(LAUDOS_DIR, f"{base_name}.pdf")
            preview_path = os.path.join(LAUDOS_DIR, f"{base_name}_preview.png")

            gerar_laudo_oficial(dados, docx_path)
            gerar_laudo_pdf(dados, pdf_path)
            render_pdf_to_preview_png(pdf_path, preview_path)

            self.send_json({
                "status": "success",
                "docx_file": f"{base_name}.docx",
                "pdf_file": f"{base_name}.pdf",
                "preview_file": f"{base_name}_preview.png"
            })
            return

        if path == "/api/carregar-exemplo":
            content_length = int(self.headers.get('Content-Length', 0))
            post_body = self.rfile.read(content_length)
            req_data = json.loads(post_body.decode('utf-8')) if content_length > 0 else {}
            exemplo = req_data.get("exemplo", "cookie")
            
            if exemplo == "thor":
                dados = {
                    "paciente": "Thor",
                    "especie": "Canina",
                    "raca": "Golden Retriever",
                    "sexo": "Macho Castrado",
                    "idade": "5 anos",
                    "responsavel": "Carlos",
                    "data": datetime.now().strftime("%d/%m/%Y %H:%M"),
                    "solicitante": "Dr. Pedro",
                    "clinica": "Clínica VetVida",
                    "orgaos": [
                        ("Fígado", "apresenta dimensões discretamente aumentadas (hepatomegalia leve), com parênquima apresentando hiperecogenicidade difusa e moderada atenuação sonora nos campos profundos."),
                        ("Vesícula biliar", "tópica, repleção moderada, paredes finas com discreta quantidade de sedimento biliar móvel em suspensão."),
                        ("Baço", "tópico, dimensões normais, parênquima esplênico homogêneo."),
                        ("Estômago", "estratificação parietal preservada e espessura dentro dos limites de normalidade."),
                        ("Alças Intestinais", "distribuição e peristaltismo preservados, sem sinais obstrutivos."),
                        ("Rins", "tópicos, simétricos, com dimensões normais e relação córtico-medular nítida bilateralmente."),
                        ("Vesícula Urinária", "tópica, em adequada repleção, sem sedimentos ou litíases."),
                        ("Adrenais", "dimensões e formato anatômicos conservados."),
                        ("Pâncreas", "visibilizado, espessura anatômica com ecotextura homogênea."),
                        ("Próstata e Testículos", "dimensões reduzidas, compatível com orquiectomia prévia e ausência de testículos em bolsa escrotal."),
                        ("Linfonodos", "linfonodos regionais visualizados sem evidências de linfoadenomegalia."),
                        ("Cavidade Peritoneal / Líquido Livre", "ausência de líquido livre cavitário ou alterações no peritônio.")
                    ],
                    "conclusoes": [
                        "Hepatomegalia discreta associada à hiperecogenicidade difusa do parênquima hepático (suspeita de esteatose ou hepatopatia vacuolar).",
                        "Discreta lama biliar em vesícula biliar sem sinais obstrutivos.",
                        "Demais órgãos abdominais sem alterações ultrassonográficas detectáveis."
                    ],
                    "alertas": []
                }
            else:
                from gerar_laudo import dados_cookie
                dados = dados_cookie

            self.send_json({"dados": dados})
            return

        self.send_response(404)
        self.end_headers()

    def handle_upload_fotos(self):
        ct = self.headers.get("Content-Type", "")
        cl = int(self.headers.get("Content-Length", 0))
        if "boundary=" not in ct:
            self.send_json({"error": "Invalido"}, 400)
            return
        boundary = ct.split("boundary=")[1].split(";")[0].strip().encode("ascii")
        parts = self.rfile.read(cl).split(b"--" + boundary)
        fotos = []
        for p in parts:
            if b'filename="' in p and b'\r\n\r\n' in p:
                hdr, content = p.split(b'\r\n\r\n', 1)
                if content.endswith(b'\r\n'):
                    content = content[:-2]
                m = re.search(rb'filename="([^"]+)"', hdr)
                if not m or not m.group(1):
                    continue
                orig = m.group(1).decode("utf-8", errors="ignore")
                uname = f"{uuid.uuid4().hex[:8]}_{re.sub(r'[^a-zA-Z0-9._-]', '_', orig)}"
                spath = os.path.join(UPLOADS_DIR, uname)
                with open(spath, "wb") as out:
                    out.write(content)
                lbl = re.sub(r'[\d_-]+', ' ', os.path.splitext(orig)[0]).strip().upper()
                fotos.append({"filename": uname, "path": spath, "url": f"/uploads/{uname}", "legenda": lbl})
        self.send_json({"status": "success", "fotos": fotos})

    def handle_upload_audio(self):
        content_type = self.headers.get('Content-Type', '')
        content_length = int(self.headers.get('Content-Length', 0))

        if 'boundary=' in content_type:
            boundary = content_type.split('boundary=')[1].encode('ascii')
            body = self.rfile.read(content_length)

            parts = body.split(b'--' + boundary)
            file_data = None
            filename = f"audio_{int(time.time())}.wav"

            for p in parts:
                if b'filename="' in p:
                    # Extrai nome do arquivo
                    header_part, content = p.split(b'\r\n\r\n', 1)
                    content = content.rstrip(b'\r\n--')
                    m = re.search(rb'filename="([^"]+)"', header_part)
                    if m:
                        filename = m.group(1).decode('utf-8', errors='ignore')
                    file_data = content
                    break

            if file_data:
                task_id = str(uuid.uuid4())
                save_path = os.path.join(UPLOADS_DIR, f"{task_id}_{filename}")
                with open(save_path, "wb") as f:
                    f.write(file_data)

                set_task(task_id, {
                    "status": "queued",
                    "progress": 5,
                    "stage": "Áudio enviado. Iniciando transcrição...",
                    "filename": filename
                })

                # Inicia pipeline em background thread
                t = threading.Thread(target=run_transcription_pipeline, args=(task_id, save_path, filename))
                t.daemon = True
                t.start()

                self.send_json({"task_id": task_id, "status": "started"})
                return

        self.send_json({"error": "Formato de upload inválido"}, 400)

    def serve_file(self, file_path, content_type=None, as_attachment=False):
        if not os.path.exists(file_path):
            self.send_response(404)
            self.end_headers()
            return

        if not content_type:
            content_type, _ = mimetypes.guess_type(file_path)
            if not content_type:
                content_type = "application/octet-stream"

        file_size = os.path.getsize(file_path)
        self.send_response(200)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(file_size))
        if as_attachment:
            filename = os.path.basename(file_path)
            self.send_header('Content-Disposition', f'attachment; filename="{filename}"')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()

        with open(file_path, 'rb') as f:
            shutil.copyfileobj(f, self.wfile)


def run_server(port=8000):
    for p in range(port, port + 10):
        try:
            server = ThreadedHTTPServer(('0.0.0.0', p), VetReportRequestHandler)
            print(f"================================================================")
            print(f"🩺 Servidor Escriba Clínico DUDA iniciado com sucesso!")
            print(f"👉 Acesse no navegador: http://localhost:{p}")
            print(f"================================================================")
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                print("\nEncerrando servidor...")
                server.server_close()
            return
        except OSError:
            print(f"Porta {p} ocupada, tentando {p+1}...")
    print("Não foi possível encontrar uma porta disponível.")


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    run_server(port)
