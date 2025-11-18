// frontend/app.js
const messagesContainer = document.getElementById('messages');
const input = document.getElementById('mensaje');
const btnSend = document.getElementById('btnSend');

function addMessage(content, isUser = false) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isUser ? 'user' : 'nexa'}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = isUser ? 'Tú' : 'N';
    
    const contentDiv = document.createElement('div');
    contentDiv.className = 'message-content';
    contentDiv.textContent = content;
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(contentDiv);
    messagesContainer.appendChild(messageDiv);
    
    // Scroll al final
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showTyping() {
    const typingDiv = document.createElement('div');
    typingDiv.className = 'message nexa';
    typingDiv.id = 'typing-indicator';
    
    const avatar = document.createElement('div');
    avatar.className = 'message-avatar';
    avatar.textContent = 'N';
    
    const typingContent = document.createElement('div');
    typingContent.className = 'typing-indicator';
    for (let i = 0; i < 3; i++) {
        const dot = document.createElement('div');
        dot.className = 'typing-dot';
        typingContent.appendChild(dot);
    }
    
    typingDiv.appendChild(avatar);
    typingDiv.appendChild(typingContent);
    messagesContainer.appendChild(typingDiv);
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function removeTyping() {
    const typing = document.getElementById('typing-indicator');
    if (typing) {
        typing.remove();
    }
}

async function enviar() {
    const mensaje = input.value.trim();
    if (!mensaje) {
        return;
    }

    // Agregar mensaje del usuario
    addMessage(mensaje, true);
    input.value = '';
    
    // Deshabilitar botón
    btnSend.disabled = true;
    
    // Mostrar indicador de escritura
    showTyping();

    try {
        const res = await fetch("/recomendar", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mensaje }),
        });

        if (!res.ok) {
            const errorText = await res.text();
            console.error("Error del servidor:", res.status, errorText);
            throw new Error(`Error ${res.status}`);
        }

        const data = await res.json();
        removeTyping();
        addMessage(data.respuesta, false);
    } catch (err) {
        console.error("Error completo:", err);
        removeTyping();
        addMessage("Lo siento, hubo un error al procesar tu solicitud. Por favor, intenta nuevamente.", false);
    } finally {
        btnSend.disabled = false;
        input.focus();
    }
}

// Permitir enviar con Enter
input.addEventListener('keypress', function(e) {
    if (e.key === 'Enter' && !btnSend.disabled) {
        enviar();
    }
});

// Focus inicial
input.focus();
