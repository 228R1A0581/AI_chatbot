document.addEventListener('DOMContentLoaded', () => {
    const chatBox = document.getElementById('chat-box');
    const userInput = document.getElementById('user-input');
    const sendBtn = document.getElementById('send-btn');

    // Send message on button click
    sendBtn.addEventListener('click', sendMessage);

    // Send message on Enter key
    userInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });

    // Core send function
    function sendMessage() {
        const message = userInput.value.trim();
        if (!message) return;

        // Display user message
        addMessage(message, 'user');
        userInput.value = '';

        // Show typing effect
        showTypingIndicator();

        // Send to Flask backend
        sendToBackend(message);
    }

    // Add chat message
    function addMessage(text, sender) {
        const messageElement = document.createElement('div');
        messageElement.classList.add('message', sender);

        const avatar = document.createElement('div');
        avatar.classList.add('avatar');
        avatar.textContent = sender === 'user' ? '👤' : '🤖';

        const bubble = document.createElement('div');
        bubble.classList.add('bubble');
        bubble.textContent = text;

        messageElement.appendChild(avatar);
        messageElement.appendChild(bubble);
        chatBox.appendChild(messageElement);

        scrollToBottom();
    }

    // Show typing dots
    function showTypingIndicator() {
        const typingElement = document.createElement('div');
        typingElement.id = 'typing-indicator';
        typingElement.classList.add('message', 'bot');

        const avatar = document.createElement('div');
        avatar.classList.add('avatar');
        avatar.textContent = '🤖';

        const bubble = document.createElement('div');
        bubble.classList.add('bubble', 'typing-indicator');

        for (let i = 0; i < 3; i++) {
            const dot = document.createElement('span');
            bubble.appendChild(dot);
        }

        typingElement.appendChild(avatar);
        typingElement.appendChild(bubble);
        chatBox.appendChild(typingElement);

        scrollToBottom();
    }

    // Remove typing
    function removeTypingIndicator() {
        const typingElement = document.getElementById('typing-indicator');
        if (typingElement) typingElement.remove();
    }

    // Keep chat scrolled down
    function scrollToBottom() {
        chatBox.scrollTop = chatBox.scrollHeight;
    }

    // Backend connection
    function sendToBackend(message) {
        fetch('/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message: message })
        })
        .then(response => {
            if (!response.ok) throw new Error('Network error');
            return response.json();
        })
        .then(data => {
            removeTypingIndicator();
            const reply = data.response || "I'm sorry, I didn't understand that.";
            addMessage(reply, 'bot');
        })
        .catch(error => {
            removeTypingIndicator();
            console.error('Error:', error);
            addMessage("⚠️ Sorry, something went wrong. Please try again.", 'bot');
        });
    }

    // Quick reply support
    window.quickReply = function(message) {
        userInput.value = message;
        sendMessage();
    };
});
