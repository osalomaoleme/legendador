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


def generate_video_from_words(job_id, video_path, words, options):
    """Helper para gerar ASS e queimar no vídeo."""
    jobs[job_id]["progress"] = 50
    jobs[job_id]["status"] = "generating"
    jobs[job_id]["message"] = "Gerando legendas dinâmicas..."
    
    video_info = get_video_info(video_path)
    ass_path = os.path.join(UPLOAD_FOLDER, f"{job_id}.ass")
    
    generate_ass(
        words=words,
        output_path=ass_path,
        highlight_color=options.get("highlight_color", "#22D3EE"),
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
    
    original_name = os.path.splitext(os.path.basename(video_path))[0]
    output_filename = f"{original_name}_legendado_{job_id}.mp4"
    output_path = os.path.join(OUTPUT_FOLDER, output_filename)
    
    def on_progress(pct):
        jobs[job_id]["progress"] = 60 + int(pct * 0.4)
    
    burn_subtitles(video_path, ass_path, output_path, progress_callback=on_progress)
    
    jobs[job_id]["output_file"] = output_filename
    
    try:
        os.remove(ass_path)
    except OSError:
        pass


def process_video(job_id, video_path, options):
    """Processa o vídeo inicial em background thread."""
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
            
        jobs[job_id]["words"] = words
        
        # 2. Gerar vídeo
        generate_video_from_words(job_id, video_path, words, options)
        
        jobs[job_id]["status"] = "review"
        jobs[job_id]["progress"] = 100
        jobs[job_id]["message"] = "Pronto para revisão!"
        jobs[job_id]["word_count"] = len(words)
        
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
        "words": [],
        "video_path": saved_path,
        "options": options,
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
    if job["status"] not in ["review", "done"] or not job["output_file"]:
        return jsonify({"error": "Vídeo ainda não está pronto"}), 400
    
    output_path = os.path.join(OUTPUT_FOLDER, job["output_file"])
    if not os.path.exists(output_path):
        return jsonify({"error": "Arquivo não encontrado"}), 404
    
    return send_file(output_path, as_attachment=True, download_name=job["output_file"])


@app.route("/stream/<job_id>")
def stream_video(job_id):
    """Stream do vídeo para o player do navegador (aceita Range requests)."""
    if job_id not in jobs:
        return jsonify({"error": "Job não encontrado"}), 404
        
    job = jobs[job_id]
    if not job.get("output_file"):
        return jsonify({"error": "Vídeo não disponível"}), 404
        
    output_path = os.path.join(OUTPUT_FOLDER, job["output_file"])
    if not os.path.exists(output_path):
        return jsonify({"error": "Arquivo não encontrado"}), 404
        
    return send_file(output_path, mimetype="video/mp4")


@app.route("/words/<job_id>")
def get_words(job_id):
    """Retorna as palavras transcritas para edição."""
    if job_id not in jobs:
        return jsonify({"error": "Job não encontrado"}), 404
    return jsonify({"words": jobs[job_id].get("words", [])})


def regenerate_video_thread(job_id, words):
    """Regenera o vídeo em background com as palavras corrigidas."""
    try:
        job = jobs[job_id]
        job["words"] = words
        job["word_count"] = len(words)
        
        generate_video_from_words(job_id, job["video_path"], words, job["options"])
        
        job["status"] = "review"
        job["progress"] = 100
        job["message"] = "Vídeo atualizado com sucesso!"
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["message"] = f"Erro ao regenerar: {str(e)}"
        print(f"[App] Erro na regeneração do job {job_id}: {e}")


@app.route("/regenerate/<job_id>", methods=["POST"])
def regenerate(job_id):
    """Recebe palavras corrigidas e inicia regeneração do vídeo."""
    if job_id not in jobs:
        return jsonify({"error": "Job não encontrado"}), 404
        
    data = request.json
    if not data or "words" not in data:
        return jsonify({"error": "Dados inválidos"}), 400
        
    jobs[job_id]["status"] = "queued_regen"
    jobs[job_id]["progress"] = 0
    jobs[job_id]["message"] = "Preparando recriação das legendas..."
    
    thread = threading.Thread(target=regenerate_video_thread, args=(job_id, data["words"]))
    thread.daemon = True
    thread.start()
    
    return jsonify({"status": "ok"})


def trim_video_thread(job_id, start_time, end_time):
    """Corta o vídeo processado em background."""
    try:
        import subprocess
        
        job = jobs[job_id]
        job["status"] = "trimming"
        job["progress"] = 50
        job["message"] = "Recortando vídeo..."
        
        current_output = os.path.join(OUTPUT_FOLDER, job["output_file"])
        trimmed_filename = f"trimmed_{job_id}.mp4"
        trimmed_output = os.path.join(OUTPUT_FOLDER, trimmed_filename)
        
        # Calcular duração do corte
        def parse_time(t_str):
            parts = t_str.split(":")
            if len(parts) == 3:
                return int(parts[0])*3600 + int(parts[1])*60 + float(parts[2])
            return int(parts[0])*60 + float(parts[1])
            
        start_sec = parse_time(start_time)
        end_sec = parse_time(end_time)
        duration = end_sec - start_sec
        
        cmd = [
            "ffmpeg", "-y",
            "-i", current_output,
            "-ss", str(start_sec),
            "-t", str(duration),
            "-c", "copy",
            trimmed_output
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        
        # Atualizar arquivo final
        job["output_file"] = trimmed_filename
        job["status"] = "review"
        job["progress"] = 100
        job["message"] = "Vídeo recortado com sucesso!"
        
    except Exception as e:
        jobs[job_id]["status"] = "error"
        jobs[job_id]["message"] = f"Erro no recorte: {str(e)}"
        print(f"[App] Erro no recorte do job {job_id}: {e}")


@app.route("/trim/<job_id>", methods=["POST"])
def trim(job_id):
    """Inicia o recorte do vídeo gerado."""
    if job_id not in jobs:
        return jsonify({"error": "Job não encontrado"}), 404
        
    data = request.json
    if not data or "start" not in data or "end" not in data:
        return jsonify({"error": "Parâmetros start e end são obrigatórios"}), 400
        
    jobs[job_id]["status"] = "queued_trim"
    jobs[job_id]["progress"] = 0
    jobs[job_id]["message"] = "Preparando recorte..."
    
    thread = threading.Thread(target=trim_video_thread, args=(job_id, data["start"], data["end"]))
    thread.daemon = True
    thread.start()
    
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print("=" * 60)
    print("  🎬 LEGENDADOR DE VÍDEOS")
    print("  Legendas dinâmicas estilo TikTok/Instagram")
    print("  Acesse: http://localhost:5000")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000)
