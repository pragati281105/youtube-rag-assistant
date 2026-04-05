/* app.js */
const API_BASE_URL = 'http://127.0.0.1:8000';

function formatApiError(data, fallback) {
    const d = data && data.detail;
    if (typeof d === 'string') return d;
    if (Array.isArray(d)) {
        return d.map((x) => (x && x.msg) ? x.msg : JSON.stringify(x)).join(' ');
    }
    return fallback || 'Request failed';
}

// DOM Elements
const urlInput = document.getElementById('youtube-url');
const processBtn = document.getElementById('process-btn');
const processingStatus = document.getElementById('processing-status');
const workspace = document.getElementById('workspace');

const chatHistory = document.getElementById('chat-history');
const chatInput = document.getElementById('chat-input');
const sendBtn = document.getElementById('send-btn');

const btnSummary = document.getElementById('btn-summary');
const btnConcepts = document.getElementById('btn-concepts');
const btnQuiz = document.getElementById('btn-quiz');

let isProcessing = false;
let isVideoProcessed = false;

// Initialize Marked for Markdown parsing
marked.setOptions({
    breaks: true,
    gfm: true
});

// Auto-resize textarea
chatInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = (this.scrollHeight < 150 ? this.scrollHeight : 150) + 'px';
    sendBtn.disabled = this.value.trim().length === 0;
});

chatInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        if (!sendBtn.disabled) {
            sendMessage();
        }
    }
});

// API Calls
async function processVideo() {
    const url = urlInput.value.trim();
    if (!url || isProcessing) return;

    // Very basic YouTube URL validation
    if (!url.includes('youtube') && !url.includes('youtu.be')) {
        alert('Please enter a valid YouTube URL');
        return;
    }

    isProcessing = true;
    processBtn.disabled = true;
    urlInput.disabled = true;
    processingStatus.classList.remove('hidden');

    try {
        const response = await fetch(`${API_BASE_URL}/process-video`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url })
        });

        let data = {};
        try {
            data = await response.json();
        } catch (_) {
            /* non-JSON body */
        }

        if (response.ok) {
            processingStatus.innerHTML = '<i class="fa-solid fa-check text-green-500" style="color: var(--accent-green)"></i><span style="color: var(--accent-green)">Video processed successfully!</span>';
            isVideoProcessed = true;
            workspace.classList.remove('hidden');
            
            // Optionally auto-summarize or just wait for user
            setTimeout(() => {
                processingStatus.classList.add('hidden');
            }, 3000);
        } else {
            throw new Error(formatApiError(data, 'Failed to process video'));
        }
    } catch (error) {
        processingStatus.innerHTML = `<i class="fa-solid fa-triangle-exclamation" style="color: var(--accent-red)"></i><span style="color: var(--accent-red)">Error: ${error.message}</span>`;
        processBtn.disabled = false;
        urlInput.disabled = false;
    } finally {
        isProcessing = false;
    }
}

async function sendMessage(textOverride = null) {
    const text = textOverride || chatInput.value.trim();
    if (!text || !isVideoProcessed) return;

    if (!textOverride) {
        chatInput.value = '';
        chatInput.style.height = 'auto';
        sendBtn.disabled = true;
    }

    appendMessage('user', text);
    const typingId = showTypingIndicator();

    try {
        const response = await fetch(`${API_BASE_URL}/ask`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question: text })
        });

        const data = await response.json();
        removeTypingIndicator(typingId);

        if (response.ok) {
            appendMessage('ai', data.answer);
        } else {
            appendMessage('ai', `Error: ${data.detail || 'Could not get an answer.'}`);
        }
    } catch (error) {
        removeTypingIndicator(typingId);
        appendMessage('ai', `Error: Cannot connect to the server.`);
    }
}

async function handleAction(endpoint, actionName) {
    if (!isVideoProcessed) return;
    
    appendMessage('user', `Can you ${actionName.toLowerCase()}?`);
    const typingId = showTypingIndicator();

    try {
        const response = await fetch(`${API_BASE_URL}/${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' }
        });

        const data = await response.json();
        removeTypingIndicator(typingId);

        if (response.ok) {
            if (endpoint === 'summary') {
                appendMessage('ai', data.summary || data.answer || JSON.stringify(data));
            } else if (endpoint === 'quiz') {
                appendMessage('ai', data.quiz || data.answer || JSON.stringify(data));
            }
        } else {
            appendMessage('ai', `Error: ${data.detail || 'Action failed.'}`);
        }
    } catch (error) {
        removeTypingIndicator(typingId);
        appendMessage('ai', `Error: Cannot connect to the server.`);
    }
}

// UI Helpers
function appendMessage(sender, text) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${sender}-message`;

    const icon = sender === 'user' ? 'fa-user' : 'fa-robot';
    
    // Parse markdown for AI responses
    let htmlContent = sender === 'ai' ? marked.parse(text) : text;

    // Minor formatting logic to convert quiz/cards if needed, but standard marked handles it well
    // We wrap it in content
    msgDiv.innerHTML = `
        <div class="avatar"><i class="fa-solid ${icon}"></i></div>
        <div class="content">
            ${sender === 'ai' ? htmlContent : `<p>${escapeHTML(text)}</p>`}
        </div>
    `;

    chatHistory.appendChild(msgDiv);
    scrollToBottom();
}

function showTypingIndicator() {
    const id = 'typing-' + Date.now();
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ai-message`;
    msgDiv.id = id;
    
    msgDiv.innerHTML = `
        <div class="avatar"><i class="fa-solid fa-robot"></i></div>
        <div class="content">
            <div class="typing-indicator">
                <div class="dot"></div>
                <div class="dot"></div>
                <div class="dot"></div>
            </div>
        </div>
    `;
    
    chatHistory.appendChild(msgDiv);
    scrollToBottom();
    return id;
}

function removeTypingIndicator(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

function scrollToBottom() {
    chatHistory.scrollTop = chatHistory.scrollHeight;
}

function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, tag => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        "'": '&#39;',
        '"': '&quot;'
    }[tag]));
}

// Event Listeners
processBtn.addEventListener('click', processVideo);
btnSummary.addEventListener('click', () => handleAction('summary', 'Summarize Video'));
btnQuiz.addEventListener('click', () => handleAction('quiz', 'Generate Quiz'));
btnConcepts.addEventListener('click', () => sendMessage('What are the key concepts of this video?'));
