"""
Legendador de Vídeos — Flask Backend
Ferramenta web para adicionar legendas dinâmicas estilo TikTok/Instagram.
"""

import os
import sys
import glob
import uuid
import json
import threading
from flask import Flask, render_template, request, jsonify, send_file

# Garantir que FFmpeg está no PATH (instalado via winget)
def _ensure_ffmpeg_in_path():
    """Encontra e adiciona FFmpeg ao PATH se necessário."""
    # Testar se já está no PATH
    import shutil
    if shutil.which("ffmpeg"):
        return
    
    # Procurar no diretório de pacotes do WinGet
    winget_dir = os.path.join(
        os.environ.get("LOCALAPPDATA", ""),
        "Microsoft", "WinGet", "Packages"
    )
    if os.path.isdir(winget_dir):
        for root, dirs, files in os.walk(winget_dir):
            if "ffmpeg.exe" in files:
                print(f"[App] FFmpeg encontrado em: {root}")
                os.environ["PATH"] = root + os.pathsep + os.environ.get("PATH", "")
                return
    
    # Tentar caminhos comuns
    common_paths = [
        r"C:\ffmpeg\bin",
        r"C:\Program Files\ffmpeg\bin",
        r"C:\tools\ffmpeg\bin",
    ]
    for p in common_paths:
        if os.path.isfile(os.path.join(p, "ffmpeg.exe")):
            os.environ["PATH"] = p + os.pathsep + os.environ.get("PATH", "")
            return
    
    print("[App] AVISO: FFmpeg não encontrado! A transcrição pode falhar.")

_ensure_ffmpeg_in_path()

from transcriber import transcribe
from subtitle_generator import generate_ass
from video_processor import burn_subtitles, get_video_info

app = Flask(__name__)

# Configurações
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
OUTPUT_FOLDER = os.path.join(BASE_DIR, "output")
ALLOWED_EXTENSIONS = {"mp4", "mov", "avi", "mkv", "webm"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

# Estado dos jobs em processamento
jobs = {}


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def process_video(job_id, video_path, options):
    """Processa o vídeo em background thread."""
    try:
        jobs[job_id]["status"] = "transcribing"
        jobs[job_id]["progress"] = 10
        jobs[job_id]["message"] = "Transcrevendo áudio com IA..."
        
        # 1. Transcrever
        words = transcribe(video_path, model_size="medium")
        
        if not words:
            jobs[job_id]["status"] = "error"
            jobs[job_id]["message"] = "Nenhuma fala detectada no vídeo."
            return
        
        jobs[job_id]["progress"] = 50
        jobs[job_id]["status"] = "generating"
        jobs[job_id]["message"] = "Gerando legendas dinâmicas..."
        
        # 2. Obter info do vídeo
        video_info = get_video_info(video_path)
        
        # 3. Gerar legendas ASS
        ass_path = os.path.join(UPLOAD_FOLDER, f"{job_id}.ass")
        generate_ass(
            words=words,
            output_path=ass_path,
            highlight_color=options.get("highlight_color", "#FFFF00"),
            text_color=options.get("text_color", "#FFFFFF"),
            font_size=options.get("font_size", "M"),
            position=options.get("position", "center"),
            video_width=video_info["width"],
            video_height=video_info["height"],
            words_per_group=int(options.get("words_per_group", 3))
        )
        
        jobs[job_id]["progress"] = 60
        jobs[job_id]["status"] = "burning"
        jobs[job_id]["message"] = "Renderizando legendas no vídeo..."
        
        # 4. Queimar legendas no vídeo
        original_name = os.path.splitext(os.path.basename(video_path))[0]
        output_filename = f"{original_name}_legendado.mp4"
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)
        
        def on_progress(pct):
            jobs[job_id]["progress"] = 60 + int(pct * 0.4)  # 60-100%
        
        burn_subtitles(video_path, ass_path, output_path, progress_callback=on_progress)
        
        jobs[job_id]["status"] = "done"
        jobs[job_id]["progress"] = 100
        jobs[job_id]["message"] = "Vídeo processado com sucesso!"
        jobs[job_id]["output_file"] = output_filename
        jobs[job_id]["word_count"] = len(words)
        
        # Limpar arquivo temporário ASS
        try:
            os.remove(ass_path)
        except OSError:
            pass
        
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["message"] = f"Erro: {str(e)}"
        print(f"[App] Erro no job {job_id}: {e}")
        import traceback
        traceback.print_exc()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "video" not in request.files:
        return jsonify({"error": "Nenhum vídeo enviado"}), 400
    
    file = request.files["video"]
    if file.filename == "":
        return jsonify({"error": "Nenhum arquivo selecionado"}), 400
    
    if not allowed_file(file.filename):
        return jsonify({"error": f"Formato não suportado. Use: {', '.join(ALLOWED_EXTENSIONS)}"}), 400
    
    # Salvar arquivo
    job_id = str(uuid.uuid4())[:8]
    ext = file.filename.rsplit(".", 1)[1].lower()
    saved_path = os.path.join(UPLOAD_FOLDER, f"{job_id}.{ext}")
    file.save(saved_path)
    
    # Opções de customização
    options = {
        "highlight_color": request.form.get("highlight_color", "#FFFF00"),
        "text_color": request.form.get("text_color", "#FFFFFF"),
        "font_size": request.form.get("font_size", "M"),
        "position": request.form.get("position", "center"),
        "words_per_group": request.form.get("words_per_group", "3")
    }
    
    # Criar job
    jobs[job_id] = {
        "status": "queued",
        "progress": 0,
        "message": "Iniciando processamento...",
        "output_file": None,
        "word_count": 0
    }
    
    # Processar em background
    thread = threading.Thread(target=process_video, args=(job_id, saved_path, options))
    thread.daemon = True
    thread.start()
    
    return jsonify({"job_id": job_id})


@app.route("/status/<job_id>")
def status(job_id):
    if job_id not in jobs:
        return jsonify({"error": "Job não encontrado"}), 404
    return jsonify(jobs[job_id])


@app.route("/download/<job_id>")
def download(job_id):
    if job_id not in jobs:
        return jsonify({"error": "Job não encontrado"}), 404
    
    job = jobs[job_id]
    if job["status"] != "done" or not job["output_file"]:
        return jsonify({"error": "Vídeo ainda não está pronto"}), 400
    
    output_path = os.path.join(OUTPUT_FOLDER, job["output_file"])
    if not os.path.exists(output_path):
        return jsonify({"error": "Arquivo não encontrado"}), 404
    
    return send_file(output_path, as_attachment=True, download_name=job["output_file"])


if __name__ == "__main__":
    print("=" * 60)
    print("  🎬 LEGENDADOR DE VÍDEOS")
    print("  Legendas dinâmicas estilo TikTok/Instagram")
    print("  Acesse: http://localhost:5000")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000)
