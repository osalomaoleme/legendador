# Legendador

**Legendas dinâmicas estilo TikTok & Instagram para seus vídeos — gratuito e open source.**

Ferramenta web local que transcreve o áudio do seu vídeo usando IA (Whisper) e adiciona legendas animadas palavra-por-palavra, com um box colorido que "pula" entre as palavras conforme são faladas.

---

## Features

- **Transcrição automática** com IA (OpenAI Whisper) — suporte a Português BR
- **Box animado** que pula entre as palavras (estilo TikTok/Reels)
- **Customizável**: cor do destaque, cor do texto, tamanho da fonte, posição
- **Interface web** moderna com drag & drop
- **100% gratuito** — roda localmente no seu PC, sem API paga

---

## Como baixar e usar

### 1. Baixar o projeto
Clique no botão verde **"Code"** → **"Download ZIP"** no topo desta página, ou [clique aqui para baixar](../../archive/refs/heads/main.zip).

### 2. Extrair e instalar

**Pré-requisito:** Tenha o [Python](https://www.python.org/downloads/) instalado (marque **"Add Python to PATH"** na instalação).

#### Windows
1. Extraia o ZIP
2. Dê dois cliques em **`instalar.bat`** — ele instala tudo automaticamente
3. Depois, dê dois cliques em **`iniciar.bat`** para abrir o Legendador

#### macOS / Linux
```bash
unzip legendador-main.zip
cd legendador-main
chmod +x instalar.sh iniciar.sh
./instalar.sh    # Instala tudo
./iniciar.sh     # Abre o Legendador
```

### 3. Usar
- Acesse **http://localhost:5000** no navegador
- Faça upload do vídeo
- Escolha as cores e estilo
- Clique em **"Gerar Legendas"**
- Baixe o vídeo legendado

> **Nota:** Na primeira execução, o modelo de IA (~1.5GB) será baixado automaticamente.

---

## Tecnologias

| Tecnologia | Função |
|---|---|
| [OpenAI Whisper](https://github.com/openai/whisper) | Transcrição de áudio com timestamps |
| [FFmpeg](https://ffmpeg.org/) | Processamento de vídeo |
| [Flask](https://flask.palletsprojects.com/) | Backend web |
| ASS (Advanced SubStation Alpha) | Formato de legendas estilizadas |

---

## Licença

Este projeto é licenciado sob a [MIT License](LICENSE) — use, modifique e distribua livremente, mantendo os créditos.

**Criado por Salomão Leme**
