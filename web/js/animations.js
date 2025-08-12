/**
 * Fix-It Buddy - Advanced Animation System
 * Uses GSAP for smooth animations and transitions
 */

// Initialize GSAP animations when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    // Initial animations
    initLoadAnimations();
    
    // Set up observers for scroll-triggered animations
    setupScrollAnimations();
    
    // Initialize particle backgrounds
    initParticleBackgrounds();
});

/**
 * Initial load animations for UI elements
 */
function initLoadAnimations() {
    // Staggered fade-in animation for header elements
    gsap.from('.app-header > *', {
        opacity: 0,
        y: -20,
        duration: 0.6,
        stagger: 0.15,
        ease: 'power3.out',
        clearProps: 'all'
    });
    
    // Staggered entrance for sidebar items
    gsap.from('.appliance-item', {
        opacity: 0,
        x: -30,
        duration: 0.5,
        stagger: 0.1,
        delay: 0.3,
        ease: 'back.out(1.4)',
        clearProps: 'all'
    });
    
    // Welcome message animation
    gsap.from('.message.system', {
        opacity: 0,
        y: 30,
        scale: 0.95,
        duration: 0.8,
        delay: 0.6,
        ease: 'elastic.out(1, 0.8)',
        clearProps: 'all'
    });
    
    // Subtle pulsing animation for the AI badge
    gsap.to('.ai-badge', {
        scale: 1.05,
        duration: 1,
        repeat: -1,
        yoyo: true,
        ease: 'sine.inOut'
    });
}

/**
 * Set up scroll-triggered animations
 */
function setupScrollAnimations() {
    // Create an observer for messages being scrolled into view
    const messageObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                // If message is visible, add animation class
                entry.target.classList.add('animated');
                // Stop observing after animation
                messageObserver.unobserve(entry.target);
            }
        });
    }, { threshold: 0.3 });
    
    // Observe all messages
    document.querySelectorAll('.message').forEach(message => {
        messageObserver.observe(message);
    });
}

/**
 * Creates dynamic particle backgrounds for UI elements
 */
function initParticleBackgrounds() {
    // This is a placeholder for particle.js or a similar library
    // In a real implementation, you would initialize particle effects here
    console.log('Particle backgrounds initialized');
}

/**
 * Creates typing animation for AI responses
 * @param {HTMLElement} element - The element to animate
 * @param {string} text - The text to type
 * @param {number} speed - Typing speed in milliseconds
 */
function typeWriter(element, text, speed = 30) {
    let i = 0;
    element.innerHTML = '';
    
    // Store original innerHTML to preserve HTML formatting
    const originalHTML = text;
    
    // Create temporary element to strip HTML tags for typing
    const tempDiv = document.createElement('div');
    tempDiv.innerHTML = text;
    const plainText = tempDiv.textContent || tempDiv.innerText;
    
    // Start typing animation
    function type() {
        if (i < plainText.length) {
            // Show typing indicator
            element.innerHTML = plainText.substring(0, i + 1) + '<span class="typing-cursor">|</span>';
            i++;
            setTimeout(type, speed);
        } else {
            // Typing complete, restore original HTML with formatting
            element.innerHTML = originalHTML;
            // Dispatch event when typing is complete
            element.dispatchEvent(new Event('typingComplete'));
        }
    }
    
    // Start typing
    type();
}

/**
 * Create a ripple effect on button click
 * @param {Event} event - The click event
 */
function createRipple(event) {
    const button = event.currentTarget;
    
    // Create ripple element
    const ripple = document.createElement('span');
    ripple.classList.add('ripple');
    
    // Get button dimensions
    const diameter = Math.max(button.clientWidth, button.clientHeight);
    const radius = diameter / 2;
    
    // Position ripple
    ripple.style.width = ripple.style.height = `${diameter}px`;
    ripple.style.left = `${event.clientX - button.offsetLeft - radius}px`;
    ripple.style.top = `${event.clientY - button.offsetTop - radius}px`;
    
    // Add ripple to button
    button.appendChild(ripple);
    
    // Remove ripple after animation
    setTimeout(() => {
        ripple.remove();
    }, 600);
}

/**
 * Show loading animation
 */
function showLoading() {
    const loadingOverlay = document.querySelector('.loading-overlay');
    loadingOverlay.classList.add('active');
    
    // Add animated particles to the loading screen
    gsap.to('.loading-animation', {
        rotation: 360,
        duration: 10,
        repeat: -1,
        ease: 'linear'
    });
}

/**
 * Hide loading animation
 */
function hideLoading() {
    const loadingOverlay = document.querySelector('.loading-overlay');
    
    // Fade out animation
    gsap.to(loadingOverlay, {
        opacity: 0,
        duration: 0.3,
        onComplete: () => {
            loadingOverlay.classList.remove('active');
            loadingOverlay.style.opacity = '';
        }
    });
}

/**
 * Show notification
 * @param {string} title - Notification title
 * @param {string} message - Notification message
 * @param {string} type - Notification type (success, error, info)
 */
function showNotification(title, message, type = 'info') {
    const container = document.querySelector('.notification-container');
    
    // Create notification element
    const notification = document.createElement('div');
    notification.classList.add('notification', `notification-${type}`);
    
    // Add notification content
    notification.innerHTML = `
        <div class="notification-icon">
            <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'}"></i>
        </div>
        <div class="notification-content">
            <div class="notification-title">${title}</div>
            <div class="notification-message">${message}</div>
        </div>
    `;
    
    // Add to container
    container.appendChild(notification);
    
    // Animate entrance
    setTimeout(() => {
        notification.classList.add('active');
    }, 10);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        notification.classList.remove('active');
        
        // Remove from DOM after animation
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 5000);
}

// Export animation functions for use in other scripts
window.FixItAnimations = {
    typeWriter,
    createRipple,
    showLoading,
    hideLoading,
    showNotification
};
