/**
 * Main JavaScript for Bookstore Management System
 * Handles common functionality across all pages
 */

// Global API helper functions
const API = {
    async get(endpoint) {
        try {
            const response = await fetch(endpoint);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error(`Error fetching ${endpoint}:`, error);
            throw error;
        }
    },
    
    async post(endpoint, data) {
        try {
            const response = await fetch(endpoint, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(data)
            });
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error(`Error posting to ${endpoint}:`, error);
            throw error;
        }
    }
};

// Toast notification system
const Toast = {
    show(message, type = 'info') {
        const toastContainer = document.getElementById('toast-container') || this.createContainer();
        
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.innerHTML = `
            <div class="toast-content">
                <i class="fas ${this.getIcon(type)}"></i>
                <span>${message}</span>
            </div>
        `;
        
        toastContainer.appendChild(toast);
        
        // Animate in
        setTimeout(() => toast.classList.add('show'), 10);
        
        // Remove after 3 seconds
        setTimeout(() => {
            toast.classList.remove('show');
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    },
    
    createContainer() {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.style.cssText = `
            position: fixed;
            top: 80px;
            right: 20px;
            z-index: 1000;
            display: flex;
            flex-direction: column;
            gap: 10px;
        `;
        document.body.appendChild(container);
        return container;
    },
    
    getIcon(type) {
        const icons = {
            success: 'fa-check-circle',
            error: 'fa-exclamation-circle',
            warning: 'fa-exclamation-triangle',
            info: 'fa-info-circle'
        };
        return icons[type] || icons.info;
    }
};

// Add toast styles dynamically
const toastStyles = document.createElement('style');
toastStyles.textContent = `
    .toast {
        background: var(--bg-card);
        border: 1px solid var(--border-color);
        border-radius: var(--radius-md);
        padding: 1rem 1.5rem;
        box-shadow: var(--shadow-lg);
        opacity: 0;
        transform: translateX(100px);
        transition: all 0.3s ease;
        min-width: 300px;
    }
    
    .toast.show {
        opacity: 1;
        transform: translateX(0);
    }
    
    .toast-content {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        color: var(--text-primary);
    }
    
    .toast-content i {
        font-size: 1.25rem;
    }
    
    .toast-success {
        border-left: 4px solid var(--accent-green);
    }
    
    .toast-success i {
        color: var(--accent-green);
    }
    
    .toast-error {
        border-left: 4px solid var(--accent-red);
    }
    
    .toast-error i {
        color: var(--accent-red);
    }
    
    .toast-warning {
        border-left: 4px solid var(--accent-orange);
    }
    
    .toast-warning i {
        color: var(--accent-orange);
    }
    
    .toast-info {
        border-left: 4px solid var(--accent-purple);
    }
    
    .toast-info i {
        color: var(--accent-purple);
    }
`;
document.head.appendChild(toastStyles);

// Loading indicator
const Loading = {
    show(element) {
        element.innerHTML = '<div class="spinner" style="margin: 20px auto;"></div>';
    },
    
    hide(element, content) {
        element.innerHTML = content;
    }
};

// Utility functions
const Utils = {
    formatCurrency(amount) {
        return new Intl.NumberFormat('en-US', {
            style: 'currency',
            currency: 'USD'
        }).format(amount);
    },
    
    formatNumber(number) {
        return new Intl.NumberFormat('en-US').format(number);
    },
    
    formatDate(date) {
        return new Intl.DateTimeFormat('en-US', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        }).format(new Date(date));
    },
    
    debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    },
    
    throttle(func, limit) {
        let inThrottle;
        return function(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }
};

// Chart defaults
if (typeof Chart !== 'undefined') {
    Chart.defaults.color = '#a3a3a3';
    Chart.defaults.borderColor = '#333333';
    Chart.defaults.font.family = "'Segoe UI', Tahoma, Geneva, Verdana, sans-serif";
}

// Page visibility API for pausing updates when tab is inactive
let isPageVisible = true;

document.addEventListener('visibilitychange', function() {
    isPageVisible = !document.hidden;
    
    if (isPageVisible) {
        console.log('Page visible - resuming updates');
        if (typeof loadData === 'function') {
            loadData();
        }
    } else {
        console.log('Page hidden - pausing updates');
    }
});

// Export for use in other scripts
window.API = API;
window.Toast = Toast;
window.Loading = Loading;
window.Utils = Utils;

// Console welcome message
console.log('%c🏪 Bookstore Management System', 'color: #a855f7; font-size: 20px; font-weight: bold;');
console.log('%cDark Theme UI • HTML + CSS + JavaScript + Flask', 'color: #fb923c; font-size: 14px;');
console.log('%cBuilt with ❤️ for multi-agent simulation', 'color: #4ade80; font-size: 12px;');
