
const $ = id => document.getElementById(id);

let history = [];
let recorder = null;
let audioChunks = [];
let lastAnswer = '';
let conversationId = null;

// API headers
const headers = () => {
    const h = {};
    const token = $('token').value.trim();

    if (token) {
        h.Authorization = `Bearer ${token}`;
    }

    if (conversationId) {
        h['X-Conversation-ID'] = conversationId;
    }

    return h;
};

// Display chat messages
function bubble(text, kind = 'bot', sources = []) {
    const el = document.createElement('article');
    el.className = kind;
    el.textContent = text;

    if (sources.length) {
        const sourceElement = document.createElement('div');
        sourceElement.className = 'sources';

        sourceElement.textContent =
            'Sources: ' +
            sources.slice(0, 8).map(x =>
                x.type === 'pdf'
                    ? `PDF page ${x.page}`
                    : x.url
            ).join(' | ');

        el.appendChild(sourceElement);
    }

    $('messages').appendChild(el);
    $('messages').scrollTop = $('messages').scrollHeight;

    return el;
}

// Check backend health
async function check() {
    try {
        const response = await fetch('/api/health');
        const data = await response.json();

        $('status').textContent = data.configured
            ? '● Connected'
            : '⚠ Check configuration';

    } catch {
        $('status').textContent = '● Server offline';
    }
}

check();

// Send chat message
$('chatForm').addEventListener('submit', async e => {
    e.preventDefault();

    const message = $('message').value.trim();

    if (!message) return;

    const prior = history.slice(-8);

    bubble(message, 'user');

    $('message').value = '';
    $('send').disabled = true;

    const pending = bubble('Thinking…');

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                ...headers(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                message,
                history: prior
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || 'Request failed');
        }

        pending.textContent = data.answer;

        lastAnswer = data.answer;

        conversationId = data.conversation_id || conversationId;

        // Display sources
        if (data.sources?.length) {
            const sourceElement = document.createElement('div');

            sourceElement.className = 'sources';

            sourceElement.textContent =
                'Sources: ' +
                data.sources.slice(0, 8).map(x =>
                    x.type === 'pdf'
                        ? `PDF page ${x.page}`
                        : x.url
                ).join(' | ');

            pending.appendChild(sourceElement);
        }

        // Save conversation history
        history.push(
            { role: 'user', content: message },
            { role: 'assistant', content: data.answer }
        );

        // Keep recent history only
        history = history.slice(-10);

    } catch (error) {
        pending.textContent = `Error: ${error.message}`;

    } finally {
        $('send').disabled = false;
        $('messages').scrollTop = $('messages').scrollHeight;
        $('message').focus();
    }
});

// Microphone: audio to text
$('mic').onclick = async () => {

    // Stop recording if already recording
    if (recorder && recorder.state === 'recording') {
        recorder.stop();
        $('mic').textContent = '🎤 Processing...';
        $('mic').disabled = true;
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            audio: true
        });

        audioChunks = [];

        recorder = new MediaRecorder(stream);

        recorder.ondataavailable = event => {
            if (event.data.size > 0) {
                audioChunks.push(event.data);
            }
        };

        recorder.onstop = async () => {

            stream.getTracks().forEach(track => track.stop());

            const blob = new Blob(audioChunks, {
                type: recorder.mimeType
            });

            if (!blob.size) {
                alert('No audio recorded. Please try again.');
                $('mic').disabled = false;
                $('mic').textContent = '🎤 Voice';
                return;
            }

            const formData = new FormData();

            formData.append('file', blob, 'voice.webm');

            try {
                const response = await fetch('/api/transcribe', {
                    method: 'POST',
                    headers: headers(),
                    body: formData
                });

                const result = await response.json();

                if (!response.ok) {
                    throw new Error(
                        result.detail || 'Transcription failed'
                    );
                }

                // Put transcribed text in chat input
                $('message').value = result.text || '';

                $('message').focus();

                if (!result.text) {
                    alert('No speech detected. Please try again.');
                }

            } catch (error) {
                alert(`Transcription error: ${error.message}`);

            } finally {
                $('mic').disabled = false;
                $('mic').textContent = '🎤 Voice';
            }
        };

        recorder.start();

        $('mic').textContent = '⏹ Stop recording';

    } catch (error) {
        alert(`Microphone unavailable: ${error.message}`);
    }
};

// Read latest answer aloud
$('listen').onclick = async () => {

    if (!lastAnswer) {
        alert('Ask a question first.');
        return;
    }

    $('listen').disabled = true;

    try {
        const response = await fetch('/api/speak', {
            method: 'POST',
            headers: {
                ...headers(),
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                text: lastAnswer
            })
        });

        if (!response.ok) {
            throw new Error('Speech generation unavailable');
        }

        const audioBlob = await response.blob();

        const audioUrl = URL.createObjectURL(audioBlob);

        const audio = new Audio(audioUrl);

        audio.onended = () => {
            URL.revokeObjectURL(audioUrl);
        };

        audio.onerror = () => {
            URL.revokeObjectURL(audioUrl);
        };

        await audio.play();

    } catch (error) {
        alert(error.message);

    } finally {
        $('listen').disabled = false;
    }
};
