// Configuration
const CONFIG = {
    backendUrl: 'http://localhost:5000', // Updated to port 5000
    services: ['calendar', 'gmail', 'meet']
};

// State Management
const state = {
    isAuthorized: false,
    authorizedServices: [],
    accessToken: null,
    userInfo: null
};

// DOM Elements
const elements = {
    authorizeBtn: document.getElementById('authorizeBtn'),
    testConnectionBtn: document.getElementById('testConnectionBtn'),
    chatBtn: document.getElementById('chatBtn'),
    statusMessage: document.getElementById('statusMessage'),
    testResults: document.getElementById('testResults'),
    testResultsContent: document.getElementById('testResultsContent'),
    serviceCards: document.querySelectorAll('.service-card'),
    statusBadges: document.querySelectorAll('.status-badge')
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeApp();
    attachEventListeners();
    checkAuthStatus();
});

function initializeApp() {
    console.log('🚀 LYO Testing Area initialized');

    // Check for error in URL
    const urlParams = new URLSearchParams(window.location.search);
    const error = urlParams.get('error');

    if (error) {
        showError(`Error de autenticación: ${error}`);
        // Clean URL
        window.history.replaceState({}, document.title, window.location.pathname);
    }
}

function attachEventListeners() {
    elements.authorizeBtn.addEventListener('click', handleAuthorization);
    elements.testConnectionBtn.addEventListener('click', handleTestConnection);

    // Chat button
    if (elements.chatBtn) {
        elements.chatBtn.addEventListener('click', () => {
            window.location.href = '/chat';
        });
    }
}

// Check if user is already authorized
async function checkAuthStatus() {
    console.log('🔍 Verificando estado de autenticación...');
    try {
        const response = await fetch(`${CONFIG.backendUrl}/auth/status`, {
            credentials: 'include',
            headers: {
                'Accept': 'application/json',
            }
        });

        console.log('📡 Response status:', response.status);

        if (response.ok) {
            const data = await response.json();
            console.log('📦 Auth data received:', data);

            if (data.authorized) {
                console.log('✅ Usuario autorizado');
                state.isAuthorized = true;
                state.authorizedServices = data.services || CONFIG.services;
                state.userInfo = data.user;
                updateUIAfterAuth();
            } else {
                console.log('❌ Usuario NO autorizado');
            }
        } else {
            console.log('⚠️ Response not OK');
        }
    } catch (error) {
        console.log('❌ Error verificando autenticación:', error);
    }
}

// Handle Authorization
async function handleAuthorization() {
    try {
        showLoading(elements.authorizeBtn, 'Redirigiendo...');

        // Get authorization URL from backend
        const response = await fetch(`${CONFIG.backendUrl}/auth/authorize`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                services: CONFIG.services
            })
        });

        if (!response.ok) {
            const errData = await response.json().catch(() => ({}));
            throw new Error(errData.error || `Error ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();

        // Redirect to Google OAuth
        window.location.href = data.auth_url;

    } catch (error) {
        console.error('Error:', error);
        showError(`Error al iniciar autorización: ${error.message}. Verifica que el servidor esté corriendo en el puerto 5000.`);
        resetButton(elements.authorizeBtn, 'Autorizar con Google');
    }
}

// Test Connection to Services
async function handleTestConnection() {
    if (!state.isAuthorized) {
        showError('Debes autorizar primero los servicios');
        return;
    }

    showLoading(elements.testConnectionBtn, 'Probando...');
    elements.testResults.classList.remove('hidden');
    elements.testResultsContent.innerHTML = '<div class="loading"></div>';

    try {
        const results = await Promise.all([
            testService('calendar'),
            testService('gmail'),
            testService('meet')
        ]);

        displayTestResults(results);
        resetButton(elements.testConnectionBtn, 'Probar Conexión');

    } catch (error) {
        console.error('Error:', error);
        showError('Error al probar las conexiones');
        resetButton(elements.testConnectionBtn, 'Probar Conexión');
    }
}

// Test individual service
async function testService(serviceName) {
    try {
        const response = await fetch(`${CONFIG.backendUrl}/api/${serviceName}/test`, {
            credentials: 'include'
        });

        const data = await response.json();

        return {
            service: serviceName,
            success: response.ok,
            message: data.message || data.error,
            details: data.details
        };
    } catch (error) {
        return {
            service: serviceName,
            success: false,
            message: `Error de conexión: ${error.message}`,
            details: null
        };
    }
}

// Display test results
function displayTestResults(results) {
    const serviceNames = {
        calendar: 'Google Calendar',
        gmail: 'Gmail',
        meet: 'Google Meet'
    };

    const serviceIcons = {
        calendar: '📅',
        gmail: '📧',
        meet: '📹'
    };

    elements.testResultsContent.innerHTML = results.map(result => `
        <div class="test-result-item ${result.success ? 'success' : 'error'}">
            <div>
                <div class="test-result-label">
                    ${serviceIcons[result.service]} ${serviceNames[result.service]}
                </div>
                <div class="test-result-value">${result.message}</div>
                ${result.details ? `<div class="test-result-value" style="margin-top: 0.5rem; font-size: 0.85rem;">${JSON.stringify(result.details, null, 2)}</div>` : ''}
            </div>
            <div style="font-size: 1.5rem;">
                ${result.success ? '✅' : '❌'}
            </div>
        </div>
    `).join('');
}

// Update UI after successful authorization
function updateUIAfterAuth() {
    // Update status message
    elements.statusMessage.classList.remove('hidden');

    // Update service badges
    state.authorizedServices.forEach(service => {
        const serviceCard = document.querySelector(`[data-service="${service}"]`);
        if (serviceCard) {
            const badge = serviceCard.querySelector('.status-badge');
            if (badge) {
                badge.textContent = 'Autorizado';
                badge.classList.remove('pending');
                badge.classList.add('authorized');
            }
        }
    });

    // Enable test button
    elements.testConnectionBtn.disabled = false;

    // Enable chat button
    if (elements.chatBtn) {
        elements.chatBtn.disabled = false;
    }

    // Update authorize button
    elements.authorizeBtn.innerHTML = `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path>
            <polyline points="22 4 12 14.01 9 11.01"></polyline>
        </svg>
        <span>Autorizado</span>
    `;
    elements.authorizeBtn.style.background = 'linear-gradient(135deg, #34a853 0%, #57bb75 100%)';

    // Add user info if available
    if (state.userInfo) {
        const userInfoHtml = `
            <div style="margin-top: 1rem; padding: 1rem; background: rgba(255,255,255,0.03); border-radius: 8px;">
                <strong>Usuario:</strong> ${state.userInfo.email || state.userInfo.name || 'Usuario autenticado'}
            </div>
        `;
        // Avoid duplicating if already added
        if (!elements.statusMessage.querySelector('.user-info-added')) {
            const div = document.createElement('div');
            div.className = 'user-info-added';
            div.innerHTML = userInfoHtml;
            elements.statusMessage.querySelector('.status-text').appendChild(div);
        }
    }
}

// UI Helper Functions
function showLoading(button, text) {
    button.disabled = true;
    button.innerHTML = `
        <div class="loading"></div>
        <span>${text}</span>
    `;
}

function resetButton(button, text) {
    button.disabled = false;
    const icon = button === elements.authorizeBtn ? `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"></path>
            <polyline points="3.27 6.96 12 12.01 20.73 6.96"></polyline>
            <line x1="12" y1="22.08" x2="12" y2="12"></line>
        </svg>
    ` : `
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="22 12 18 12 15 21 9 3 6 12 2 12"></polyline>
        </svg>
    `;

    button.innerHTML = `${icon}<span>${text}</span>`;
}

function showSuccess(message) {
    console.log('✅', message);
}

function showError(message) {
    console.error('❌', message);
    alert(message);
}

// Add some animations on scroll (optional enhancement)
const observerOptions = {
    threshold: 0.1,
    rootMargin: '0px 0px -50px 0px'
};

const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
        if (entry.isIntersecting) {
            entry.target.style.animation = 'fadeIn 0.6s ease-out forwards';
        }
    });
}, observerOptions);

elements.serviceCards.forEach(card => {
    observer.observe(card);
});
