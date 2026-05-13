/* TripReal — Floating Q&A Chat Widget */

(function () {
    // ── Context injected by page ──────────────────────────────────────────────
    const ctx = window.TRIPREAL_CONTEXT || {};

    const DEFAULT_SUGGESTIONS = [
        "Where can I go for $1,500?",
        "Is Bangkok safe for solo travelers?",
        "Do I need a visa for Dubai?",
        "How much does a week in Tokyo cost?",
        "Is there a direct flight from New York to London?",
        "Best time to visit Bali?",
    ];

    function citySuggestions(city) {
        return [
            `How much is a week in ${city}?`,
            `Is ${city} safe?`,
            `Do I need a visa for ${city}?`,
            `What can I do in ${city}?`,
            `Best time to visit ${city}?`,
            `How do I get around ${city}?`,
        ];
    }

    const suggestions = ctx.city ? citySuggestions(ctx.city) : DEFAULT_SUGGESTIONS;

    // ── Build DOM ─────────────────────────────────────────────────────────────
    const widget = document.createElement('div');
    widget.id = 'tr-chat-widget';
    widget.innerHTML = `
        <button id="tr-chat-btn" aria-label="Ask TripReal">
            <span class="tr-chat-icon">💬</span>
            <span class="tr-chat-label">Ask TripReal</span>
        </button>
        <div id="tr-chat-panel" aria-hidden="true">
            <div class="tr-panel-header">
                <div class="tr-header-info">
                    <span class="tr-header-icon">✈️</span>
                    <div>
                        <div class="tr-header-title">TripReal Assistant</div>
                        <div class="tr-header-sub">Ask any travel question</div>
                    </div>
                </div>
                <button class="tr-close-btn" id="trCloseBtn" aria-label="Close">✕</button>
            </div>
            <div class="tr-messages" id="trMessages">
                <div class="tr-msg tr-msg-bot">
                    <div class="tr-msg-bubble">
                        👋 Hi! I can answer questions like:<br>
                        <em>"Is there a direct flight from Bangkok to Singapore?"</em><br>
                        <em>"How much does a week in Tokyo cost?"</em><br>
                        <em>"Do I need a visa for Dubai?"</em>
                    </div>
                </div>
            </div>
            <div class="tr-suggestions" id="trSuggestions">
                ${suggestions.slice(0, 4).map(s => `<button class="tr-suggestion-chip" onclick="trAsk('${s.replace(/'/g, "\\'")}')">${s}</button>`).join('')}
            </div>
            <div class="tr-input-row">
                <input type="text" id="trInput" placeholder="Ask anything about travel…" autocomplete="off">
                <button id="trSendBtn" aria-label="Send">➤</button>
            </div>
        </div>
    `;
    document.body.appendChild(widget);

    // ── State ─────────────────────────────────────────────────────────────────
    let isOpen = false;

    function open() {
        isOpen = true;
        document.getElementById('tr-chat-panel').classList.add('tr-open');
        document.getElementById('tr-chat-btn').classList.add('tr-active');
        document.getElementById('trInput').focus();
    }

    function close() {
        isOpen = false;
        document.getElementById('tr-chat-panel').classList.remove('tr-open');
        document.getElementById('tr-chat-btn').classList.remove('tr-active');
    }

    document.getElementById('tr-chat-btn').addEventListener('click', () => isOpen ? close() : open());
    document.getElementById('trCloseBtn').addEventListener('click', close);

    // ── Send ──────────────────────────────────────────────────────────────────
    window.trAsk = function (question) {
        if (!question.trim()) return;
        if (!isOpen) open();
        document.getElementById('trSuggestions').style.display = 'none';
        appendMsg(question, 'user');
        document.getElementById('trInput').value = '';
        showTyping();
        fetch('/api/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                question,
                origin: ctx.origin || '',
                destination: ctx.city || '',
            }),
        })
            .then(r => r.json())
            .then(data => {
                removeTyping();
                const html = formatAnswer(data.answer || 'Sorry, I couldn\'t answer that.');
                const extras = [];
                if (data.rome2rio) {
                    extras.push(`<a href="${data.rome2rio}" target="_blank" rel="noopener" class="tr-rome2rio-link">🌍 See all options on Rome2Rio →</a>`);
                }
                appendBotMsg(html + extras.join(''), data.suggestions || []);
            })
            .catch(() => {
                removeTyping();
                appendMsg('Sorry, something went wrong. Please try again.', 'bot');
            });
    };

    document.getElementById('trSendBtn').addEventListener('click', () => trAsk(document.getElementById('trInput').value));
    document.getElementById('trInput').addEventListener('keydown', e => { if (e.key === 'Enter') trAsk(e.target.value); });

    // ── Rendering helpers ─────────────────────────────────────────────────────
    function formatAnswer(text) {
        return text
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
            .replace(/\*(.+?)\*/g, '<em>$1</em>')
            .replace(/_(.*?)_/g, '<em>$1</em>')
            .replace(/\n/g, '<br>');
    }

    function appendMsg(text, type) {
        const el = document.createElement('div');
        el.className = `tr-msg tr-msg-${type}`;
        el.innerHTML = `<div class="tr-msg-bubble">${type === 'user' ? escHtml(text) : text}</div>`;
        document.getElementById('trMessages').appendChild(el);
        scrollBottom();
    }

    function appendBotMsg(html, followUps) {
        const el = document.createElement('div');
        el.className = 'tr-msg tr-msg-bot';
        let inner = `<div class="tr-msg-bubble">${html}</div>`;
        if (followUps && followUps.length) {
            inner += `<div class="tr-followups">${followUps.slice(0, 3).map(s => `<button class="tr-followup-chip" onclick="trAsk('${s.replace(/'/g, "\\'")}')">${s}</button>`).join('')}</div>`;
        }
        el.innerHTML = inner;
        document.getElementById('trMessages').appendChild(el);
        scrollBottom();
    }

    function showTyping() {
        const el = document.createElement('div');
        el.className = 'tr-msg tr-msg-bot tr-typing-msg';
        el.innerHTML = '<div class="tr-msg-bubble tr-typing"><span></span><span></span><span></span></div>';
        document.getElementById('trMessages').appendChild(el);
        scrollBottom();
    }

    function removeTyping() {
        const t = document.querySelector('.tr-typing-msg');
        if (t) t.remove();
    }

    function scrollBottom() {
        const m = document.getElementById('trMessages');
        m.scrollTop = m.scrollHeight;
    }

    function escHtml(str) {
        return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }
})();
