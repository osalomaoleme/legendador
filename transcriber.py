"""
Módulo de transcrição de áudio usando OpenAI Whisper.
Extrai texto com word-level timestamps para legendas dinâmicas.
"""

import whisper
import os


def transcribe(video_path: str, model_size: str = "medium") -> list[dict]:
    """
    Transcreve o áudio de um vídeo e retorna palavras com timestamps.
    
    Args:
        video_path: Caminho para o arquivo de vídeo
        model_size: Tamanho do modelo Whisper (tiny, base, small, medium, large)
    
    Returns:
        Lista de dicts com { word, start, end }
    """
    print(f"[Transcriber] Carregando modelo Whisper '{model_size}'...")
    model = whisper.load_model(model_size)
    
    print(f"[Transcriber] Transcrevendo: {os.path.basename(video_path)}")
    result = model.transcribe(
        video_path,
        language="pt",
        word_timestamps=True,
        verbose=False
    )
    
    words = []
    for segment in result.get("segments", []):
        for word_info in segment.get("words", []):
            words.append({
                "word": word_info["word"].strip(),
                "start": word_info["start"],
                "end": word_info["end"]
            })
    
    print(f"[Transcriber] {len(words)} palavras transcritas.")
    return words


def transcribe_with_segments(video_path: str, model_size: str = "medium") -> dict:
    """
    Transcreve e retorna tanto as palavras quanto os segmentos completos.
    
    Returns:
        Dict com { words: [...], segments: [...], text: str }
    """
    print(f"[Transcriber] Carregando modelo Whisper '{model_size}'...")
    model = whisper.load_model(model_size)
    
    print(f"[Transcriber] Transcrevendo: {os.path.basename(video_path)}")
    result = model.transcribe(
        video_path,
        language="pt",
        word_timestamps=True,
        verbose=False
    )
    
    words = []
    for segment in result.get("segments", []):
        for word_info in segment.get("words", []):
            words.append({
                "word": word_info["word"].strip(),
                "start": word_info["start"],
                "end": word_info["end"]
            })
    
    segments = []
    for seg in result.get("segments", []):
        segments.append({
            "text": seg["text"].strip(),
            "start": seg["start"],
            "end": seg["end"]
        })
    
    print(f"[Transcriber] {len(words)} palavras, {len(segments)} segmentos.")
    return {
        "words": words,
        "segments": segments,
        "text": result.get("text", "")
    }
