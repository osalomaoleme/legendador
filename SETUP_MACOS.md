# Legendador — Guia de Instalação (macOS)

## Pré-requisitos

### 1. Python 3.8+
O macOS geralmente vem com Python, mas verifique:
```bash
python3 --version
```
Se não tiver, instale via Homebrew:
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install python
```

### 2. FFmpeg
```bash
brew install ffmpeg
```

### 3. Fonte Montserrat (opcional, melhora a legenda)
```bash
brew install --cask font-montserrat
```
Se preferir não instalar, as legendas usarão a fonte padrão do sistema.

---

## Instalação do Legendador

```bash
# 1. Navegar até a pasta do projeto
cd /caminho/para/legendador

# 2. Criar ambiente virtual (recomendado)
python3 -m venv venv
source venv/bin/activate

# 3. Instalar dependências
pip install -r requirements.txt
```

> **Nota:** Na primeira execução, o Whisper vai baixar o modelo `medium` (~1.5GB).
> Certifique-se de ter espaço em disco e conexão com a internet.

---

## Executar

```bash
# Ativar ambiente virtual (se criou)
source venv/bin/activate

# Rodar o servidor
python app.py
```

Acesse **http://localhost:5000** no navegador.

---

## Possíveis problemas no macOS

| Problema | Solução |
|---|---|
| `pip: command not found` | Use `pip3` em vez de `pip` |
| `python: command not found` | Use `python3` em vez de `python` |
| FFmpeg não encontrado | Rode `brew install ffmpeg` |
| Erro de permissão | Rode com `sudo` ou crie um venv |
| Modelo Whisper lento | MacBooks com Apple Silicon (M1/M2/M3) rodam mais rápido |
