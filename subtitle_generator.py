"""
Gerador de legendas ASS com estilo TikTok/Instagram.
Frase inteira fica visível com um box colorido que "pula" entre as palavras.
"""

import os


def _seconds_to_ass_time(seconds: float) -> str:
    """Converte segundos para formato de tempo ASS (H:MM:SS.CC)."""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int((seconds % 1) * 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _hex_to_ass_color(hex_color: str) -> str:
    """
    Converte cor hex (#RRGGBB) para formato ASS (&HBBGGRR&).
    ASS usa BGR reverso.
    """
    hex_color = hex_color.lstrip("#")
    r = hex_color[0:2]
    g = hex_color[2:4]
    b = hex_color[4:6]
    return f"&H00{b}{g}{r}&".upper()


def _create_ass_header(
    video_width: int = 1080,
    video_height: int = 1920,
    font_name: str = "Montserrat ExtraBold",
    font_size: int = 52,
    text_color: str = "#FFFFFF",
    outline_color: str = "#000000",
    position: str = "center"
) -> str:
    """Cria o cabeçalho do arquivo ASS com estilos."""
    
    ass_text_color = _hex_to_ass_color(text_color)
    ass_outline_color = _hex_to_ass_color(outline_color)
    
    # Posição vertical
    if position == "center":
        margin_v = int(video_height * 0.30)
    else:
        margin_v = int(video_height * 0.05)
    
    # 5 = center-center, 2 = bottom-center
    alignment = 2 if position == "bottom" else 5
    
    header = f"""[Script Info]
Title: Legendas Dinamicas
ScriptType: v4.00+
PlayResX: {video_width}
PlayResY: {video_height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},{ass_text_color},&H000000FF&,{ass_outline_color},&H00000000&,-1,0,0,0,100,100,0,0,1,3,1,{alignment},40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    return header


def _group_words_into_phrases(words: list[dict], max_words: int = 5, gap_threshold: float = 0.6) -> list[list[dict]]:
    """
    Agrupa palavras em frases baseado em:
    - Gaps de silêncio entre palavras (> gap_threshold = nova frase)
    - Máximo de palavras por frase para legibilidade
    """
    phrases = []
    current_phrase = []
    
    for i, word in enumerate(words):
        if not word["word"]:
            continue
        
        # Verificar se deve iniciar nova frase
        if current_phrase:
            gap = word["start"] - current_phrase[-1]["end"]
            
            if gap > gap_threshold or len(current_phrase) >= max_words:
                phrases.append(current_phrase)
                current_phrase = []
        
        current_phrase.append(word)
    
    if current_phrase:
        phrases.append(current_phrase)
    
    return phrases


def generate_ass(
    words: list[dict],
    output_path: str,
    highlight_color: str = "#FFFF00",
    text_color: str = "#FFFFFF",
    font_size: str = "M",
    position: str = "center",
    video_width: int = 1080,
    video_height: int = 1920,
    words_per_group: int = 4
) -> str:
    """
    Gera arquivo ASS com estilo TikTok: frase visível inteira + box que pula entre palavras.
    
    O efeito é:
    - A frase inteira aparece e fica visível
    - Um retângulo colorido de fundo "pula" para cada palavra conforme ela é falada
    - Quando a frase termina, aparece a próxima
    """
    
    # Mapear tamanho da fonte
    size_map = {"P": 38, "M": 52, "G": 68}
    actual_font_size = size_map.get(font_size, 52)
    
    # Cores no formato ASS
    ass_highlight = _hex_to_ass_color(highlight_color)
    ass_text = _hex_to_ass_color(text_color)
    
    # Cabeçalho
    header = _create_ass_header(
        video_width=video_width,
        video_height=video_height,
        font_size=actual_font_size,
        text_color=text_color,
        position=position
    )
    
    # Agrupar palavras em frases
    phrases = _group_words_into_phrases(words, max_words=words_per_group)
    
    events = []
    
    for phrase in phrases:
        phrase_start = phrase[0]["start"]
        phrase_end = phrase[-1]["end"]
        
        # Para cada palavra na frase, gerar uma linha de diálogo
        # mostrando TODAS as palavras, mas com o box na palavra atual
        for word_idx, current_word in enumerate(phrase):
            word_start = current_word["start"]
            word_end = current_word["end"]
            
            # Construir o texto completo da frase
            text_parts = []
            for j, w in enumerate(phrase):
                word_upper = w["word"].upper()
                
                if j == word_idx:
                    # PALAVRA DESTACADA: box colorido de fundo
                    # \3c = cor do outline (usado como fundo com bord grosso)
                    # \xbord/\ybord = tamanho do box
                    # \shad0 = sem sombra no highlight
                    # \bord = espessura do contorno (cria o efeito de caixa)
                    text_parts.append(
                        f"{{\\3c{ass_highlight}\\bord10\\xbord15\\ybord10\\shad0\\c{ass_text}}}{word_upper}{{\\r}}"
                    )
                else:
                    # Palavras normais: texto branco com outline preto fino
                    text_parts.append(word_upper)
            
            line_text = " ".join(text_parts)
            
            start_time = _seconds_to_ass_time(word_start)
            end_time = _seconds_to_ass_time(word_end)
            
            event = f"Dialogue: 0,{start_time},{end_time},Default,,0,0,0,,{line_text}"
            events.append(event)
    
    # Escrever arquivo
    content = header + "\n".join(events) + "\n"
    
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
    
    print(f"[SubtitleGen] Arquivo ASS gerado: {output_path}")
    print(f"[SubtitleGen] {len(phrases)} frases, {len(events)} eventos de legenda.")
    
    return output_path
