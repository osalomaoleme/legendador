/**
 * Legendador — Frontend Logic
 * Upload, opções de customização, polling de status, download
 */

document.addEventListener('DOMContentLoaded', () => {
    // === Elements ===
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const fileInfo = document.getElementById('file-info');
    const videoPreview = document.getElementById('video-preview');
    const fileName = document.getElementById('file-name');
    const fileSize = document.getElementById('file-size');
    const removeFileBtn = document.getElementById('remove-file');

    const uploadSection = document.getElementById('upload-section');
    const optionsSection = document.getElementById('options-section');
    const progressSection = document.getElementById('progress-section');
    const resultSection = document.getElementById('result-section');
    const reviewSection = document.getElementById('review-section');
    const errorSection = document.getElementById('error-section');

    const startBtn = document.getElementById('start-btn');
    const downloadBtn = document.getElementById('download-btn');
    const newVideoBtn = document.getElementById('new-video-btn');
    const retryBtn = document.getElementById('retry-btn');
    const saveTextBtn = document.getElementById('save-text-btn');
    const trimBtn = document.getElementById('trim-btn');

    const progressFill = document.getElementById('progress-fill');
    const progressPercent = document.getElementById('progress-percent');
    const progressMessage = document.getElementById('progress-message');
    const errorMessage = document.getElementById('error-message');

    const reviewPlayer = document.getElementById('review-player');
    const wordsContainer = document.getElementById('words-container');
    const trimStart = document.getElementById('trim-start');
    const trimEnd = document.getElementById('trim-end');

    // === State ===
    let selectedFile = null;
    let currentJobId = null;
    let pollingInterval = null;

    let options = {
        highlight_color: '#22D3EE',
        text_color: '#FFFFFF',
        font_size: 'M',
        position: 'center',
        words_per_group: '3'
    };

    // === File Upload ===
    dropZone.addEventListener('click', () => fileInput.click());

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('drag-over');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('drag-over');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('drag-over');
        const files = e.dataTransfer.files;
        if (files.length > 0) handleFile(files[0]);
    });

    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) handleFile(e.target.files[0]);
    });

    function handleFile(file) {
        const validExtensions = ['.mp4', '.mov', '.avi', '.mkv', '.webm'];
        const ext = '.' + file.name.split('.').pop().toLowerCase();

        if (!validExtensions.includes(ext)) {
            alert('Formato não suportado. Use: MP4, MOV, AVI, MKV ou WEBM');
            return;
        }

        selectedFile = file;

        // Show file info
        fileName.textContent = file.name;
        fileSize.textContent = formatFileSize(file.size);

        // Video preview
        const url = URL.createObjectURL(file);
        videoPreview.src = url;
        videoPreview.load();

        dropZone.classList.add('hidden');
        fileInfo.classList.remove('hidden');
        optionsSection.classList.remove('hidden');

        // Animate options
        optionsSection.style.animation = 'none';
        requestAnimationFrame(() => {
            optionsSection.style.animation = 'fadeInUp 0.5s ease';
        });
    }

    removeFileBtn.addEventListener('click', () => {
        resetUpload();
    });

    function resetUpload() {
        selectedFile = null;
        fileInput.value = '';
        videoPreview.src = '';
        dropZone.classList.remove('hidden');
        fileInfo.classList.add('hidden');
        optionsSection.classList.add('hidden');
    }

    // === Option Buttons ===

    // Highlight colors
    document.querySelectorAll('.color-btn:not(.text-color-btn)').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.color-btn:not(.text-color-btn)').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            options.highlight_color = btn.dataset.color;
            document.getElementById('custom-color').value = btn.dataset.color;
        });
    });

    document.getElementById('custom-color').addEventListener('input', (e) => {
        document.querySelectorAll('.color-btn:not(.text-color-btn)').forEach(b => b.classList.remove('active'));
        options.highlight_color = e.target.value;
    });

    // Text colors
    document.querySelectorAll('.text-color-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.text-color-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            options.text_color = btn.dataset.color;
        });
    });

    // Font size
    document.querySelectorAll('.size-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.size-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            options.font_size = btn.dataset.size;
        });
    });

    // Position
    document.querySelectorAll('.pos-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.pos-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            options.position = btn.dataset.position;
        });
    });

    // Words per group
    document.querySelectorAll('.wpg-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.wpg-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            options.words_per_group = btn.dataset.wpg;
        });
    });

    // === Start Processing ===
    startBtn.addEventListener('click', async () => {
        if (!selectedFile) return;

        startBtn.disabled = true;

        const formData = new FormData();
        formData.append('video', selectedFile);
        formData.append('highlight_color', options.highlight_color);
        formData.append('text_color', options.text_color);
        formData.append('font_size', options.font_size);
        formData.append('position', options.position);
        formData.append('words_per_group', options.words_per_group);

        try {
            const response = await fetch('/upload', {
                method: 'POST',
                body: formData
            });

            const data = await response.json();

            if (response.ok && data.job_id) {
                currentJobId = data.job_id;
                showSection('progress');
                startPolling();
            } else {
                showError(data.error || 'Erro ao enviar vídeo');
            }
        } catch (err) {
            showError('Erro de conexão: ' + err.message);
        }
    });

    // === Status Polling ===
    function startPolling() {
        pollingInterval = setInterval(async () => {
            try {
                const response = await fetch(`/status/${currentJobId}`);
                const data = await response.json();

                updateProgress(data);

                if (data.status === 'review') {
                    clearInterval(pollingInterval);
                    showReview(data);
                } else if (data.status === 'done') {
                    clearInterval(pollingInterval);
                    showReview(data);
                } else if (data.status === 'error') {
                    clearInterval(pollingInterval);
                    showError(data.message);
                }
            } catch (err) {
                console.error('Polling error:', err);
            }
        }, 1000);
    }

    function updateProgress(data) {
        const pct = data.progress || 0;
        progressFill.style.width = pct + '%';
        progressPercent.textContent = pct + '%';
        progressMessage.textContent = data.message || 'Processando...';
    }

    async function showReview(data) {
        showSection('review');

        // Load video
        reviewPlayer.src = `/stream/${currentJobId}?t=${new Date().getTime()}`;

        // Fetch and render words
        try {
            const res = await fetch(`/words/${currentJobId}`);
            const wordData = await res.json();
            if (wordData.words) {
                renderWords(wordData.words);
            }
        } catch (err) {
            console.error('Error fetching words:', err);
        }
    }

    let currentWords = [];

    function renderWords(words) {
        currentWords = words;
        wordsContainer.innerHTML = '';

        words.forEach((w, index) => {
            if (!w.word) return;

            const box = document.createElement('div');
            box.className = 'word-box';
            box.textContent = w.word;
            box.title = `${w.start.toFixed(2)}s - ${w.end.toFixed(2)}s`;

            // Play video at this word
            box.addEventListener('click', (e) => {
                if (box.classList.contains('editing')) return;

                reviewPlayer.currentTime = w.start;
                reviewPlayer.play();
                setTimeout(() => reviewPlayer.pause(), (w.end - w.start) * 1000 + 200);
            });

            // Double click to edit
            box.addEventListener('dblclick', () => {
                if (box.classList.contains('editing')) return;
                box.classList.add('editing');

                const input = document.createElement('input');
                input.className = 'word-input';
                input.value = w.word;

                box.textContent = '';
                box.appendChild(input);
                input.focus();

                const saveWord = () => {
                    const newVal = input.value.trim();
                    currentWords[index].word = newVal;
                    box.classList.remove('editing');
                    box.textContent = newVal || '[removido]';
                };

                input.addEventListener('blur', saveWord);
                input.addEventListener('keydown', (e) => {
                    if (e.key === 'Enter') saveWord();
                });
            });

            wordsContainer.appendChild(box);
        });
    }

    // Save Text Corrections
    saveTextBtn.addEventListener('click', async () => {
        saveTextBtn.disabled = true;
        saveTextBtn.textContent = '⏳ Salvando...';

        try {
            const res = await fetch(`/regenerate/${currentJobId}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ words: currentWords })
            });

            if (res.ok) {
                showSection('progress');
                saveTextBtn.disabled = false;
                saveTextBtn.textContent = '💾 Salvar Correções';
                startPolling();
            } else {
                alert('Erro ao salvar.');
                saveTextBtn.disabled = false;
                saveTextBtn.textContent = '💾 Salvar Correções';
            }
        } catch (err) {
            alert('Erro de conexão.');
            saveTextBtn.disabled = false;
        }
    });

    // Trim Video
    trimBtn.addEventListener('click', async () => {
        const start = trimStart.value.trim();
        const end = trimEnd.value.trim();

        if (!start || !end) {
            alert('Preencha os tempos de início e fim. Ex: 00:10 e 01:25');
            return;
        }

        trimBtn.disabled = true;
        trimBtn.textContent = '⏳ Cortando...';

        try {
            const res = await fetch(`/trim/${currentJobId}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ start, end })
            });

            if (res.ok) {
                showSection('progress');
                trimBtn.disabled = false;
                trimBtn.textContent = 'Recortar';
                startPolling();
            } else {
                alert('Erro ao cortar vídeo.');
                trimBtn.disabled = false;
                trimBtn.textContent = 'Recortar';
            }
        } catch (err) {
            alert('Erro de conexão.');
            trimBtn.disabled = false;
        }
    });

    // === Download ===
    downloadBtn.addEventListener('click', () => {
        if (currentJobId) {
            window.location.href = `/download/${currentJobId}`;
        }
    });

    // === New Video ===
    newVideoBtn.addEventListener('click', () => {
        resetAll();
    });

    retryBtn.addEventListener('click', () => {
        resetAll();
    });

    // === Helpers ===
    function showSection(section) {
        uploadSection.classList.add('hidden');
        optionsSection.classList.add('hidden');
        progressSection.classList.add('hidden');
        reviewSection.classList.add('hidden');
        errorSection.classList.add('hidden');

        switch (section) {
            case 'upload':
                uploadSection.classList.remove('hidden');
                break;
            case 'progress':
                progressSection.classList.remove('hidden');
                break;
            case 'review':
                reviewSection.classList.remove('hidden');
                break;
            case 'error':
                errorSection.classList.remove('hidden');
                break;
        }
    }

    function showError(msg) {
        errorMessage.textContent = msg;
        showSection('error');
    }

    function resetAll() {
        clearInterval(pollingInterval);
        selectedFile = null;
        currentJobId = null;
        fileInput.value = '';
        videoPreview.src = '';
        progressFill.style.width = '0%';
        progressPercent.textContent = '0%';
        startBtn.disabled = false;

        dropZone.classList.remove('hidden');
        fileInfo.classList.add('hidden');

        showSection('upload');
        uploadSection.classList.remove('hidden');
        optionsSection.classList.add('hidden');
    }

    function formatFileSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
        if (bytes < 1073741824) return (bytes / 1048576).toFixed(1) + ' MB';
        return (bytes / 1073741824).toFixed(1) + ' GB';
    }
});
