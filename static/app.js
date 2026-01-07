// Configuration
const API_BASE_URL = window.location.origin;
let accessToken = null;
let currentCards = [];
let currentCardIndex = 0;

// Initialize app
document.addEventListener('DOMContentLoaded', async () => {
    // Check if running in Telegram WebApp
    if (window.Telegram && window.Telegram.WebApp) {
        const tg = window.Telegram.WebApp;
        tg.ready();
        tg.expand();
        
        // Get user data from Telegram
        const initData = tg.initDataUnsafe;
        if (initData && initData.user) {
            await authenticate(initData.user);
        } else {
            showAuthScreen();
        }
    } else {
        // Development mode - use mock data
        console.warn('Running outside Telegram WebApp - using mock authentication');
        await authenticate({
            id: 123456789,
            username: 'test_user',
            first_name: 'Test'
        });
    }
});

async function authenticate(telegramUser) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/auth`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                telegram_id: telegramUser.id,
                username: telegramUser.username,
                first_name: telegramUser.first_name
            })
        });

        if (!response.ok) {
            throw new Error('Authentication failed');
        }

        const data = await response.json();
        accessToken = data.access_token;
        
        await loadCards();
    } catch (error) {
        console.error('Auth error:', error);
        showAuthScreen();
    }
}

async function loadCards() {
    const loadingEl = document.getElementById('loading');
    const cardsContainer = document.getElementById('cards-container');
    const noCardsEl = document.getElementById('no-cards');
    const statsEl = document.getElementById('ready-count');
    const controlsEl = document.getElementById('card-controls');

    try {
        loadingEl.style.display = 'block';
        cardsContainer.innerHTML = '';
        noCardsEl.style.display = 'none';
        controlsEl.style.display = 'none';

        const response = await fetch(`${API_BASE_URL}/api/cards/ready`, {
            headers: {
                'Authorization': `Bearer ${accessToken}`
            }
        });

        if (!response.ok) {
            throw new Error('Failed to load cards');
        }

        const data = await response.json();
        currentCards = data.cards || [];
        currentCardIndex = 0;

        loadingEl.style.display = 'none';
        statsEl.textContent = currentCards.length;

        if (currentCards.length === 0) {
            noCardsEl.style.display = 'block';
        } else {
            renderCard(currentCards[currentCardIndex]);
            controlsEl.style.display = 'flex';
        }
    } catch (error) {
        console.error('Error loading cards:', error);
        loadingEl.innerHTML = '<p style="color: white;">Ошибка загрузки карточек</p>';
    }
}

function renderCard(card) {
    const container = document.getElementById('cards-container');
    
    const cardEl = document.createElement('div');
    cardEl.className = 'card';
    cardEl.id = 'current-card';
    cardEl.innerHTML = `
        <div class="card-inner">
            <div class="card-front">
                <div class="card-word">${escapeHtml(card.russian_word)}</div>
                ${card.image_path ? `<img src="${API_BASE_URL}${card.image_path}" alt="${escapeHtml(card.russian_word)}" class="card-image">` : ''}
                <div class="hint">Нажмите чтобы перевернуть</div>
            </div>
            <div class="card-back">
                <div class="card-word">${escapeHtml(card.english_word)}</div>
                ${card.audio_path ? `
                    <div class="card-audio">
                        <button class="audio-btn" onclick="playAudio('${API_BASE_URL}${card.audio_path}')">🔊</button>
                    </div>
                ` : ''}
                <div class="hint">Ответьте правильно или неправильно</div>
            </div>
        </div>
    `;

    cardEl.onclick = function(e) {
        if (e.target.classList.contains('audio-btn')) {
            return; // Don't flip on audio button click
        }
        cardEl.classList.toggle('flipped');
    };

    container.innerHTML = '';
    container.appendChild(cardEl);
}

function playAudio(audioUrl) {
    const audio = new Audio(audioUrl);
    audio.play().catch(error => {
        console.error('Error playing audio:', error);
    });
}

async function markCorrect() {
    await submitReview(true);
}

async function markIncorrect() {
    await submitReview(false);
}

async function submitReview(isCorrect) {
    if (currentCards.length === 0) return;

    const currentCard = currentCards[currentCardIndex];
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/cards/${currentCard.id}/review`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${accessToken}`
            },
            body: JSON.stringify({
                is_correct: isCorrect
            })
        });

        if (!response.ok) {
            throw new Error('Failed to submit review');
        }

        // Move to next card
        currentCardIndex++;
        
        if (currentCardIndex < currentCards.length) {
            renderCard(currentCards[currentCardIndex]);
        } else {
            // All cards reviewed, reload
            await loadCards();
        }
    } catch (error) {
        console.error('Error submitting review:', error);
        alert('Ошибка при сохранении ответа');
    }
}

function showAuthScreen() {
    document.getElementById('loading').style.display = 'none';
    document.getElementById('auth-screen').style.display = 'block';
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

