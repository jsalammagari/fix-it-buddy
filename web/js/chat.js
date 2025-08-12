/**
 * Fix-It Buddy - Chat API Integration
 * Handles communication with the Fix-It Buddy backend API
 */

// Chat configuration
const API_CONFIG = {
    BASE_URL: 'http://localhost:9000', // Updated port for API access
    ENDPOINTS: {
        CHAT: '/chat/ask',
        HEALTH: '/chat/health'
    },
    HEADERS: {
        'Content-Type': 'application/json'
    }
};

// Chat history storage
let chatHistory = [];

document.addEventListener('DOMContentLoaded', () => {
    // Initialize API connection
    checkAPIConnection();
    
    // Set up event listeners
    initChatEventListeners();
});

/**
 * Check API connection status and update UI accordingly
 */
async function checkAPIConnection() {
    try {
        const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.HEALTH}`);
        const data = await response.json();
        
        if (response.ok) {
            console.log('API connection established:', data);
            window.FixItAnimations.showNotification(
                'Connected to Fix-It Buddy API', 
                `Using ${data.model_info.llm_provider} with ${data.model_info.llm_model}`,
                'success'
            );
        } else {
            throw new Error('API connection failed');
        }
    } catch (error) {
        console.error('API connection error:', error);
        window.FixItAnimations.showNotification(
            'API Connection Failed', 
            'Could not connect to the Fix-It Buddy API. Using demo mode.',
            'error'
        );
        
        // Switch to demo mode (no real API calls)
        window.demoMode = true;
    }
}

/**
 * Initialize chat input and interaction event listeners
 */
function initChatEventListeners() {
    const messageInput = document.getElementById('message-input');
    const sendButton = document.getElementById('send-button');
    const brandInput = document.getElementById('brand');
    const modelInput = document.getElementById('model');
    const errorCodeInput = document.getElementById('error-code');
    
    // Send message on button click
    sendButton.addEventListener('click', () => {
        sendMessage();
    });
    
    // Send message on Enter key (but allow Shift+Enter for new lines)
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    
    // Create cool typing indicators
    messageInput.addEventListener('input', () => {
        // Add subtle particle effects when typing (placeholder)
        if (messageInput.value.length > 0 && !messageInput.classList.contains('active')) {
            messageInput.classList.add('active');
            // In a real implementation, you might add visual effects here
        } else if (messageInput.value.length === 0) {
            messageInput.classList.remove('active');
        }
    });
    
    // Add metadata highlighting
    [brandInput, modelInput, errorCodeInput].forEach(input => {
        // Highlight on focus
        input.addEventListener('focus', () => {
            input.parentElement.classList.add('active');
        });
        
        // Remove highlight on blur
        input.addEventListener('blur', () => {
            input.parentElement.classList.remove('active');
        });
        
        // Detect when a brand/model/error code is entered
        input.addEventListener('change', () => {
            if (input.value.trim()) {
                input.classList.add('filled');
                
                // Show a small notification that this metadata was captured
                const metadataType = input.id === 'brand' ? 'Brand' : 
                                    input.id === 'model' ? 'Model' : 'Error Code';
                                    
                window.FixItAnimations.showNotification(
                    `${metadataType} Added`, 
                    `${metadataType} "${input.value}" will improve troubleshooting accuracy.`,
                    'info'
                );
            } else {
                input.classList.remove('filled');
            }
        });
    });
}

/**
 * Send message to the API and display response
 */
async function sendMessage() {
    const messageInput = document.getElementById('message-input');
    const message = messageInput.value.trim();
    
    // Don't send empty messages
    if (!message) return;
    
    // Get appliance metadata
    const selectedApplianceEl = document.querySelector('.appliance-item.active');
    const applianceType = selectedApplianceEl ? selectedApplianceEl.getAttribute('data-appliance') : null;
    const brand = document.getElementById('brand').value.trim();
    const model = document.getElementById('model').value.trim();
    const errorCode = document.getElementById('error-code').value.trim();
    
    // Clear input
    messageInput.value = '';
    messageInput.style.height = '';
    
    // Add message to UI
    window.FixItUI.addUserMessage(message);
    
    // Update chat history
    chatHistory.push({
        role: 'user',
        content: message
    });
    
    // Show loading animation
    window.FixItAnimations.showLoading();
    
    try {
        let response;
        
        if (window.demoMode) {
            // Demo mode: simulate API response
            response = await simulateDemoResponse(message, applianceType, brand, model, errorCode);
        } else {
            // Real API call
            response = await callChatAPI(message, applianceType, brand, model, errorCode);
        }
        
        // Process and display response
        processResponse(response);
    } catch (error) {
        console.error('Error sending message:', error);
        
        // Show error message in chat
        const errorMessage = 'Sorry, there was an error processing your request. Please try again later.';
        window.FixItUI.addAIMessage(errorMessage);
        
        // Show notification
        window.FixItAnimations.showNotification(
            'Request Failed',
            'Could not get a response from the AI assistant.',
            'error'
        );
    } finally {
        // Hide loading animation
        window.FixItAnimations.hideLoading();
    }
}

/**
 * Call the chat API with the user's message and metadata
 */
async function callChatAPI(message, applianceType, brand, model, errorCode) {
    const requestBody = {
        query: message,
        chat_history: chatHistory,
        appliance_type: applianceType,
        brand: brand || null,
        model: model || null,
        error_code: errorCode || null
    };
    
    const response = await fetch(`${API_CONFIG.BASE_URL}${API_CONFIG.ENDPOINTS.CHAT}`, {
        method: 'POST',
        headers: API_CONFIG.HEADERS,
        body: JSON.stringify(requestBody)
    });
    
    if (!response.ok) {
        throw new Error(`API error: ${response.status}`);
    }
    
    return await response.json();
}

/**
 * Process API response and update UI
 */
function processResponse(response) {
    // Add AI message to UI with typing animation
    const aiMessageEl = window.FixItUI.addAIMessage(formatAIResponse(response.answer));
    
    // Update chat history
    chatHistory.push({
        role: 'assistant',
        content: response.answer
    });
    
    // Add citations if available
    if (response.context && response.context.length > 0) {
        updateCitationPanel(response.context);
    }
    
    // Activate citation panel after typing animation completes
    aiMessageEl.querySelector('.message-text').addEventListener('typingComplete', () => {
        // Add citation link to message
        const citationLink = document.createElement('div');
        citationLink.classList.add('citation-link');
        citationLink.innerHTML = `
            <button onclick="window.FixItUI.toggleCitations()">
                <i class="fas fa-book"></i> View ${response.context ? response.context.length : 0} sources
            </button>
        `;
        aiMessageEl.querySelector('.message-text').appendChild(citationLink);
        
        // If response mentions a specific part, offer 3D view
        if (response.answer.toLowerCase().includes('pump') || 
            response.answer.toLowerCase().includes('filter')) {
            addPartViewerButton(aiMessageEl);
        }
    });
}

/**
 * Format AI response with markdown and styling
 */
function formatAIResponse(text) {
    // Add more advanced formatting as needed
    let formattedText = text
        // Format headings
        .replace(/^### (.*$)/gm, '<h3>$1</h3>')
        // Format lists
        .replace(/^\s*\d+\.\s+(.*$)/gm, '<ol><li>$1</li></ol>')
        .replace(/^\s*[\-\*]\s+(.*$)/gm, '<ul><li>$1</li></ul>')
        // Format bold
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        // Format italic
        .replace(/\*(.*?)\*/g, '<em>$1</em>');
    
    // Fix potential duplicated list tags
    formattedText = formattedText
        .replace(/<\/ol><ol>/g, '')
        .replace(/<\/ul><ul>/g, '');
    
    // Add safety indicator if safety warnings present
    if (text.toLowerCase().includes('warning') || 
        text.toLowerCase().includes('caution') || 
        text.toLowerCase().includes('danger')) {
        formattedText = `<div class="safety-warning">
            <i class="fas fa-exclamation-triangle"></i>
            <span>Safety Information Included</span>
        </div>` + formattedText;
    }
    
    return formattedText;
}

/**
 * Update citation panel with context information
 */
function updateCitationPanel(context) {
    const citationList = document.querySelector('.citation-list');
    citationList.innerHTML = '';
    
    context.forEach((item, index) => {
        const citationEl = document.createElement('div');
        citationEl.classList.add('citation-item');
        
        // Calculate confidence class based on score
        let confidenceClass = 'low';
        const score = item.score || 0.5;
        if (score > 0.8) confidenceClass = 'high';
        else if (score > 0.6) confidenceClass = 'medium';
        
        // Create citation item
        citationEl.innerHTML = `
            <div class="citation-header">
                <h4>${item.metadata?.title || `Source ${index + 1}`}</h4>
                <div class="confidence-badge ${confidenceClass}">
                    ${Math.round(score * 100)}%
                </div>
            </div>
            <div class="citation-excerpt">${item.page_content}</div>
            <div class="citation-meta">
                ${item.metadata?.source ? `<div>Source: ${item.metadata.source}</div>` : ''}
                ${item.metadata?.brand ? `<div>Brand: ${item.metadata.brand}</div>` : ''}
                ${item.metadata?.model ? `<div>Model: ${item.metadata.model}</div>` : ''}
            </div>
        `;
        
        citationList.appendChild(citationEl);
    });
}

/**
 * Add 3D part viewer button to message
 */
function addPartViewerButton(messageEl) {
    const partButton = document.createElement('div');
    partButton.classList.add('part-viewer-button');
    partButton.innerHTML = `
        <button onclick="window.FixItUI.openModal()">
            <i class="fas fa-cubes"></i> View 3D Part Model
        </button>
    `;
    messageEl.querySelector('.message-text').appendChild(partButton);
}

/**
 * Simulate API response for demo mode
 */
async function simulateDemoResponse(message, applianceType, brand, model, errorCode) {
    // Simulate network delay
    await new Promise(resolve => setTimeout(resolve, 2000));
    
    // Different responses based on appliance type and input
    let answer = '';
    let context = [];
    
    if (message.toLowerCase().includes('not draining') && applianceType === 'washer') {
        answer = `### Washing Machine Not Draining

Based on your description, there are several possible causes for your washing machine not draining properly:

**Most Likely Cause:** Clogged drain pump filter

**Troubleshooting Steps:**
1. Make sure your washing machine is unplugged or the circuit breaker is off
2. Locate the drain pump filter (usually at the front bottom of the machine behind a small door)
3. Place a shallow pan and towels below the filter to catch water
4. Slowly turn the filter counterclockwise to remove it
5. Clean out any debris, coins, or buildup from the filter
6. Check the pump impeller (behind the filter) for obstructions
7. Replace the filter, turning clockwise until tight

**Alternative Causes:**
* Kinked or clogged drain hose
* Drain pump malfunction
* Faulty door lock preventing drain cycle
* Control board issue

**Safety Note:** Always disconnect power before accessing internal components. If the machine has standing water, be prepared for water to flow out when removing the filter.

Let me know if you've tried this solution or if you need help with any of these steps!`;

        context = [
            {
                page_content: "If your washing machine won't drain, the most common cause is a clogged drain pump filter. This should be cleaned regularly to prevent buildup of lint, coins, and small items.",
                metadata: {
                    title: "Washing Machine Troubleshooting Guide",
                    source: "Fix-It Manual Database",
                    brand: brand || "Generic"
                },
                score: 0.92
            },
            {
                page_content: "The drain pump filter is typically located at the bottom front of the machine behind a small access panel. Before removing, place a shallow container and towels to catch water that will flow out.",
                metadata: {
                    title: "Drain System Maintenance",
                    source: "Appliance Repair Database"
                },
                score: 0.87
            }
        ];
    } else if (message.toLowerCase().includes('error') || errorCode) {
        answer = `### Error Code E3 Analysis

The error code E3 on your ${brand || ''} microwave typically indicates a **sensor circuit failure**. This is often related to the humidity sensor that monitors cooking progress.

**Troubleshooting Steps:**
1. Unplug the microwave for at least 1 minute to reset the electronic control
2. Plug back in and test if the error persists
3. If the error continues, the humidity sensor may need replacement
4. This component is located behind the control panel and requires professional repair

**Important Safety Warning:** Microwaves contain high-voltage capacitors that can retain a dangerous electrical charge even when unplugged. Do not attempt to disassemble the microwave yourself.

**Recommendation:** Contact a certified appliance technician for repair, as this requires specialized tools and safety precautions.

Would you like me to help you find service options for your ${brand || 'microwave'}?`;

        context = [
            {
                page_content: "Error code E3 indicates a sensor circuit failure. The humidity sensor may be faulty or have a wiring connection issue.",
                metadata: {
                    title: "Microwave Error Code Reference",
                    source: "Appliance Error Database",
                    brand: brand || "Generic"
                },
                score: 0.95
            },
            {
                page_content: "WARNING: Microwaves contain high-voltage components that can retain charge even when unplugged. Never attempt to service internal components without proper training and tools.",
                metadata: {
                    title: "Appliance Safety Guide",
                    source: "Consumer Safety Database"
                },
                score: 0.88
            }
        ];
    } else {
        answer = `### ${applianceType ? applianceType.charAt(0).toUpperCase() + applianceType.slice(1) : 'Appliance'} Troubleshooting

Thank you for describing your issue. To help you more effectively, I need some additional information about the problem you're experiencing:

1. What specific symptoms are you noticing?
2. When did the issue start?
3. Have you noticed any unusual sounds, smells, or behavior?
4. Have you attempted any fixes already?

${brand ? `I see you have a ${brand} ${applianceType || 'appliance'}. ` : ''}${model ? `The model number ${model} will help me provide more specific guidance. ` : ''}

Once you provide more details, I can give you targeted troubleshooting steps to resolve your issue.

**Quick Tip:** Most ${applianceType || 'appliance'} issues can be diagnosed by carefully observing when and how the problem occurs. Try to note any patterns in when the problem happens.`;

        context = [
            {
                page_content: "When diagnosing appliance issues, identifying the specific symptoms, timing, and any unusual sensory indicators (sounds, smells) is essential for accurate troubleshooting.",
                metadata: {
                    title: "Appliance Diagnostic Fundamentals",
                    source: "Fix-It Manual Database"
                },
                score: 0.75
            }
        ];
    }
    
    return {
        answer: answer,
        context: context,
        query_info: {
            appliance_type: applianceType,
            brand: brand,
            model: model,
            error_code: errorCode
        }
    };
}

// Add CSS class for fancy citations
document.addEventListener('DOMContentLoaded', () => {
    const style = document.createElement('style');
    style.textContent = `
        .citation-link {
            margin-top: 16px;
            border-top: 1px solid rgba(0,0,0,0.1);
            padding-top: 12px;
        }
        
        .citation-link button {
            background: transparent;
            color: var(--primary);
            padding: 6px 12px;
            font-size: 0.875rem;
            border: 1px solid var(--primary);
            opacity: 0.8;
            transition: all 0.2s ease;
        }
        
        .citation-link button:hover {
            opacity: 1;
            background: rgba(67, 97, 238, 0.1);
        }
        
        .safety-warning {
            background: #fff3cd;
            color: #856404;
            padding: 8px 12px;
            border-radius: 4px;
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
            font-size: 0.875rem;
        }
        
        .part-viewer-button {
            margin-top: 12px;
        }
        
        .part-viewer-button button {
            background: linear-gradient(135deg, #4361ee, #3a0ca3);
            color: white;
            border-radius: 20px;
            padding: 8px 16px;
            font-size: 0.875rem;
            transition: all 0.3s ease;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
        
        .part-viewer-button button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.2);
        }
        
        .citation-item {
            background: white;
            border-radius: 8px;
            padding: 12px;
            margin-bottom: 12px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.05);
        }
        
        .citation-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 8px;
        }
        
        .citation-header h4 {
            margin: 0;
            font-size: 0.9375rem;
        }
        
        .confidence-badge {
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 0.75rem;
            font-weight: 600;
        }
        
        .confidence-badge.high {
            background: #d4edda;
            color: #155724;
        }
        
        .confidence-badge.medium {
            background: #fff3cd;
            color: #856404;
        }
        
        .confidence-badge.low {
            background: #f8d7da;
            color: #721c24;
        }
        
        .citation-excerpt {
            font-size: 0.875rem;
            line-height: 1.5;
            margin-bottom: 8px;
            color: #495057;
        }
        
        .citation-meta {
            font-size: 0.75rem;
            color: #6c757d;
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
        }
    `;
    document.head.appendChild(style);
});
