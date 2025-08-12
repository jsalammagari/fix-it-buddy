/**
 * Fix-It Buddy - Advanced UI Interactions
 * Controls the dynamic UI elements and user interactions
 */

document.addEventListener('DOMContentLoaded', () => {
    // Initialize UI components
    initThemeToggle();
    initApplianceSwitcher();
    initExpandableDetails();
    initTextareaAutoResize();
    initModalControls();
    initCitationsPanel();
    
    // Add ripple effect to all buttons
    document.querySelectorAll('button').forEach(button => {
        button.addEventListener('click', window.FixItAnimations.createRipple);
    });
    
    // Initialize 3D model viewer (placeholder)
    initModelViewer();
    
    // Show initial welcome notification
    setTimeout(() => {
        window.FixItAnimations.showNotification(
            'Welcome to Fix-It Buddy!', 
            'Your smart appliance troubleshooting assistant is ready.',
            'info'
        );
    }, 2000);
});

/**
 * Initialize dark/light theme toggle
 */
function initThemeToggle() {
    const themeToggle = document.querySelector('.theme-toggle');
    const sunIcon = themeToggle.querySelector('.fa-sun');
    const moonIcon = themeToggle.querySelector('.fa-moon');
    
    // Check for saved theme preference
    const savedTheme = localStorage.getItem('fixItBuddyTheme');
    if (savedTheme === 'dark') {
        document.body.classList.add('dark-theme');
        moonIcon.classList.add('active');
        sunIcon.classList.remove('active');
    }
    
    // Toggle theme on click
    themeToggle.addEventListener('click', () => {
        document.body.classList.toggle('dark-theme');
        moonIcon.classList.toggle('active');
        sunIcon.classList.toggle('active');
        
        // Save theme preference
        const currentTheme = document.body.classList.contains('dark-theme') ? 'dark' : 'light';
        localStorage.setItem('fixItBuddyTheme', currentTheme);
        
        // Fancy transition effect
        const overlay = document.createElement('div');
        overlay.style.position = 'fixed';
        overlay.style.top = '0';
        overlay.style.left = '0';
        overlay.style.width = '100%';
        overlay.style.height = '100%';
        overlay.style.backgroundColor = currentTheme === 'dark' ? '#121212' : '#ffffff';
        overlay.style.zIndex = '1000';
        overlay.style.pointerEvents = 'none';
        document.body.appendChild(overlay);
        
        gsap.to(overlay, {
            opacity: 0,
            duration: 0.8,
            onComplete: () => overlay.remove()
        });
    });
}

/**
 * Initialize appliance type switcher
 */
function initApplianceSwitcher() {
    const applianceItems = document.querySelectorAll('.appliance-item');
    const currentApplianceDisplay = document.querySelector('.current-appliance span');
    const currentApplianceIcon = document.querySelector('.current-appliance i');
    
    applianceItems.forEach(item => {
        item.addEventListener('click', () => {
            // Remove active class from all items
            applianceItems.forEach(i => i.classList.remove('active'));
            
            // Add active class to clicked item
            item.classList.add('active');
            
            // Update current appliance display
            const applianceText = item.querySelector('span').textContent;
            const applianceIcon = item.querySelector('i').className;
            
            // Animate change
            gsap.to(currentApplianceDisplay, { 
                opacity: 0, 
                y: -10, 
                duration: 0.2,
                onComplete: () => {
                    currentApplianceDisplay.textContent = applianceText + ' Troubleshooter';
                    currentApplianceIcon.className = applianceIcon;
                    
                    gsap.to(currentApplianceDisplay, { 
                        opacity: 1, 
                        y: 0, 
                        duration: 0.3 
                    });
                }
            });
            
            // Show notification
            window.FixItAnimations.showNotification(
                'Appliance Changed', 
                `Now troubleshooting ${applianceText} issues.`,
                'info'
            );
        });
    });
}

/**
 * Initialize expandable appliance details section
 */
function initExpandableDetails() {
    const detailsSection = document.querySelector('.appliance-details');
    const expandButton = document.querySelector('.btn-expand-details');
    let isExpanded = true;
    
    expandButton.addEventListener('click', () => {
        isExpanded = !isExpanded;
        
        if (isExpanded) {
            // Expand details
            gsap.to(detailsSection, { 
                height: 'auto', 
                opacity: 1, 
                duration: 0.3,
                onComplete: () => {
                    detailsSection.style.height = '';
                }
            });
            expandButton.innerHTML = '<i class="fas fa-chevron-up"></i>';
        } else {
            // Collapse details
            const height = detailsSection.offsetHeight;
            detailsSection.style.height = height + 'px';
            
            gsap.to(detailsSection, { 
                height: 0, 
                opacity: 0.5, 
                duration: 0.3 
            });
            expandButton.innerHTML = '<i class="fas fa-chevron-down"></i>';
        }
    });
}

/**
 * Initialize textarea auto-resize functionality
 */
function initTextareaAutoResize() {
    const textarea = document.getElementById('message-input');
    
    textarea.addEventListener('input', () => {
        // Reset height to auto to get the right scrollHeight
        textarea.style.height = 'auto';
        
        // Set new height based on content
        const newHeight = Math.min(textarea.scrollHeight, 150);
        textarea.style.height = newHeight + 'px';
    });
    
    // Focus effects
    textarea.addEventListener('focus', () => {
        textarea.parentElement.style.boxShadow = '0 0 0 2px rgba(67, 97, 238, 0.3)';
    });
    
    textarea.addEventListener('blur', () => {
        textarea.parentElement.style.boxShadow = '';
    });
}

/**
 * Initialize modal controls
 */
function initModalControls() {
    const modal = document.getElementById('parts-modal');
    const closeModalBtn = document.querySelector('.btn-close-modal');
    
    // Function to open modal
    window.openModal = function() {
        modal.classList.add('active');
        document.body.style.overflow = 'hidden';
    };
    
    // Close modal on button click
    closeModalBtn.addEventListener('click', () => {
        modal.classList.remove('active');
        document.body.style.overflow = '';
    });
    
    // Close modal when clicking outside
    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
            document.body.style.overflow = '';
        }
    });
}

/**
 * Initialize citations panel
 */
function initCitationsPanel() {
    let citationsActive = false;
    const citationsPanel = document.querySelector('.citations-panel');
    
    // Function to toggle citations panel
    window.toggleCitations = function() {
        citationsActive = !citationsActive;
        
        if (citationsActive) {
            citationsPanel.classList.add('active');
        } else {
            citationsPanel.classList.remove('active');
        }
    };
    
    // Close button functionality
    const closeBtn = document.querySelector('.btn-close-panel');
    closeBtn.addEventListener('click', () => {
        window.toggleCitations();
    });
    
    // Add example citation
    addExampleCitation();
}

/**
 * Add example citation to the panel
 */
function addExampleCitation() {
    const citationList = document.querySelector('.citation-list');
    
    const citations = [
        {
            title: 'Samsung Washing Machine Manual',
            excerpt: 'If your washing machine is not draining properly, check the drain filter located at the bottom right of the machine.',
            confidence: 0.92
        },
        {
            title: 'Troubleshooting Guide: Water Drainage Issues',
            excerpt: 'Common causes of poor drainage include clogged filters, kinked hoses, or pump failures.',
            confidence: 0.87
        }
    ];
    
    citations.forEach(citation => {
        const citationEl = document.createElement('div');
        citationEl.classList.add('citation-item');
        
        // Calculate confidence class
        let confidenceClass = 'low';
        if (citation.confidence > 0.8) confidenceClass = 'high';
        else if (citation.confidence > 0.6) confidenceClass = 'medium';
        
        citationEl.innerHTML = `
            <div class="citation-header">
                <h4>${citation.title}</h4>
                <div class="confidence-badge ${confidenceClass}">
                    ${Math.round(citation.confidence * 100)}%
                </div>
            </div>
            <div class="citation-excerpt">${citation.excerpt}</div>
        `;
        
        citationList.appendChild(citationEl);
    });
}

/**
 * Initialize 3D model viewer (placeholder)
 */
function initModelViewer() {
    console.log('3D model viewer initialized (placeholder)');
    // In a real implementation, this would initialize a WebGL-based 3D viewer
}

/**
 * Add a user message to the chat
 * @param {string} message - User message text
 */
function addUserMessage(message) {
    const chatMessages = document.querySelector('.chat-messages');
    
    // Create message element
    const messageEl = document.createElement('div');
    messageEl.classList.add('message', 'user');
    
    // Format current time
    const now = new Date();
    const timeString = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    // Add message content
    messageEl.innerHTML = `
        <div class="message-content">
            <div class="message-header">
                <div class="user-badge">You</div>
                <div class="message-time">${timeString}</div>
            </div>
            <div class="message-text">
                <p>${message}</p>
            </div>
        </div>
    `;
    
    // Add to chat
    chatMessages.appendChild(messageEl);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return messageEl;
}

/**
 * Add an AI response to the chat
 * @param {string} message - AI message HTML content
 * @param {boolean} animate - Whether to animate the typing
 */
function addAIMessage(message, animate = true) {
    const chatMessages = document.querySelector('.chat-messages');
    
    // Create message element
    const messageEl = document.createElement('div');
    messageEl.classList.add('message', 'ai');
    
    // Format current time
    const now = new Date();
    const timeString = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    
    // Create message structure
    messageEl.innerHTML = `
        <div class="message-content">
            <div class="message-header">
                <div class="ai-badge">
                    <i class="fas fa-robot"></i>
                    <span>Fix-It Buddy</span>
                </div>
                <div class="message-time">${timeString}</div>
            </div>
            <div class="message-text">
                ${animate ? '' : message}
            </div>
        </div>
    `;
    
    // Add to chat
    chatMessages.appendChild(messageEl);
    
    // Scroll to bottom
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    // Animate typing if required
    if (animate) {
        const messageTextEl = messageEl.querySelector('.message-text');
        window.FixItAnimations.typeWriter(messageTextEl, message, 10);
    }
    
    return messageEl;
}

/**
 * Clear all messages from the chat
 */
function clearChat() {
    const chatMessages = document.querySelector('.chat-messages');
    
    // Keep only the system welcome message
    const welcomeMessage = document.querySelector('.message.system');
    const messages = Array.from(chatMessages.querySelectorAll('.message:not(.system)'));
    
    // Animate removal
    messages.forEach((message, index) => {
        gsap.to(message, {
            opacity: 0,
            x: 100,
            delay: index * 0.05,
            duration: 0.3,
            onComplete: () => message.remove()
        });
    });
    
    // Show notification
    window.FixItAnimations.showNotification(
        'Chat Cleared', 
        'All messages have been cleared.',
        'success'
    );
}

// Add event listener to clear chat button
document.addEventListener('DOMContentLoaded', () => {
    const clearButton = document.querySelector('.btn-clear');
    clearButton.addEventListener('click', clearChat);
});

// Make functions available globally
window.FixItUI = {
    addUserMessage,
    addAIMessage,
    clearChat,
    openModal,
    toggleCitations
};
