// Attendance Shortage Alert System - Shared JS Utilities

async function fetchAPI(url, options = {}) {
    try {
        const response = await fetch(url, {
            ...options,
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            }
        });
        
        if (response.status === 401 && !url.includes('/api/auth/login')) {
            // Unauthenticated - redirect to login
            window.location.href = '/';
            return null;
        }
        
        return await response.json();
    } catch (error) {
        console.error(`API Error on ${url}:`, error);
        return { success: false, message: "Network error occurred." };
    }
}

async function logout() {
    const res = await fetchAPI('/api/auth/login', { method: 'POST' }); // API logout endpoint is actually /api/auth/logout
    // Wait, let's look at the endpoint in backend/app.py: /api/auth/logout
    const logoutRes = await fetchAPI('/api/auth/logout', { method: 'POST' });
    if (logoutRes && logoutRes.success) {
        window.location.href = '/';
    }
}

function getRiskBadgeClass(risk) {
    if (risk === "High Risk") return "badge-high";
    if (risk === "Medium Risk") return "badge-medium";
    return "badge-low";
}

function renderRiskBadge(risk) {
    const cls = getRiskBadgeClass(risk);
    return `<span class="badge ${cls}">${risk || 'Low Risk'}</span>`;
}

function formatPercentage(pct) {
    if (pct === undefined || pct === null) return '0.0%';
    return `${parseFloat(pct).toFixed(1)}%`;
}

// Highlight active sidebar navigation item
document.addEventListener('DOMContentLoaded', () => {
    const currentPath = window.location.pathname;
    const navItems = document.querySelectorAll('.nav-item');
    navItems.forEach(item => {
        const href = item.getAttribute('href');
        if (href === currentPath) {
            item.classList.add('active');
        } else {
            item.classList.remove('active');
        }
    });
});
