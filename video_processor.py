"""
Processador de vídeo usando FFmpeg.
Queima legendas ASS no vídeo mantendo o áudio original.
"""

import subprocess
import os
import json
import re
import threading


def get_video_info(video_path: str) -> dict:
    """
    Obtém informações do vídeo (resolução, duração, etc.) usando ffprobe.
    """
    cmd = [
        "ffprobe",
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        video_path
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        data = json.loads(result.stdout)
        
        video_stream = None
        for stream in data.get("streams", []):
            if stream["codec_type"] == "video":
                video_stream = stream
                break
        
        if video_stream:
            return {
                "width": int(video_stream.get("width", 1080)),
                "height": int(video_stream.get("height", 1920)),
                "duration": float(data.get("format", {}).get("duration", 0)),
                "codec": video_stream.get("codec_name", "unknown")
            }
    except Exception as e:
        print(f"[VideoProc] Erro ao obter info do vídeo: {e}")
    
    return {"width": 1080, "height": 1920, "duration": 0, "codec": "unknown"}


def burn_subtitles(
    video_path: str,
    ass_path: str,
    output_path: str,
    progress_callback=None
) -> str:
    """
    Queima legendas ASS no vídeo usando FFmpeg.
    Usa subprocess.run (bloqueante) para evitar deadlocks no Windows.
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    
    # Obter duração para referência
    video_info = get_video_info(video_path)
    total_duration = video_info["duration"]
    
    # Escapar o caminho do ASS para filtro do FFmpeg no Windows
    ass_path_escaped = ass_path.replace("\\", "/").replace(":", "\\:")
    
    cmd = [
        "ffmpeg",
        "-y",
        "-i", video_path,
        "-vf", f"ass='{ass_path_escaped}'",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-c:a", "copy",
        output_path
    ]
    
    print(f"[VideoProc] Processando vídeo...")
    print(f"[VideoProc] Input: {video_path}")
    print(f"[VideoProc] Output: {output_path}")
    print(f"[VideoProc] Duração: {total_duration:.1f}s")
    
    # Simular progresso incremental numa thread separada
    stop_progress = threading.Event()
    
    def simulate_progress():
        """Incrementa o progresso gradualmente enquanto o FFmpeg roda."""
        import time
        progress = 0
        # Estimar tempo: ~1 segundo por 2 segundos de vídeo (rough estimate)
        estimated_time = max(total_duration * 0.5, 10)
        step_interval = estimated_time / 95  # Chegar a 95% no tempo estimado
        
        while not stop_progress.is_set() and progress < 95:
            progress = min(progress + 1, 95)
            if progress_callback:
                progress_callback(progress)
            stop_progress.wait(step_interval)
    
    progress_thread = threading.Thread(target=simulate_progress, daemon=True)
    progress_thread.start()
    
    try:
        # Usar subprocess.run - simples e sem deadlock
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace"
        )
        
        stop_progress.set()
        progress_thread.join(timeout=2)
        
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg falhou (código {result.returncode}): {result.stderr[-500:]}")
        
        if progress_callback:
            progress_callback(100)
        
        # Verificar se o arquivo de saída foi criado
        if not os.path.exists(output_path):
            raise RuntimeError("FFmpeg não gerou o arquivo de saída.")
        
        output_size = os.path.getsize(output_path)
        print(f"[VideoProc] Vídeo processado com sucesso! ({output_size / 1024 / 1024:.1f} MB)")
        return output_path
        
    except FileNotFoundError:
        stop_progress.set()
        raise RuntimeError(
            "FFmpeg não encontrado. Instale o FFmpeg e adicione ao PATH.\n"
            "Download: https://ffmpeg.org/download.html"
        )
    except Exception as e:
        stop_progress.set()
        raise
