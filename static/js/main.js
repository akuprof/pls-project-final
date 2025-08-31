// Main JavaScript for PLS TRAVELS

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    var popoverList = popoverTriggerList.map(function(popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Auto-hide alerts after 5 seconds
    setTimeout(function() {
        var alerts = document.querySelectorAll('.alert');
        alerts.forEach(function(alert) {
            var bsAlert = new bootstrap.Alert(alert);
            if (bsAlert) {
                bsAlert.close();
            }
        });
    }, 5000);

    // Form validation enhancements
    var forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });

    // File upload preview
    var fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(function(input) {
        input.addEventListener('change', function(e) {
            var file = e.target.files[0];
            if (file) {
                var preview = document.createElement('div');
                preview.className = 'mt-2 small text-success';
                preview.innerHTML = '<i class="fas fa-check me-1"></i>File selected: ' + file.name;
                
                // Remove existing preview
                var existingPreview = input.parentNode.querySelector('.file-preview');
                if (existingPreview) {
                    existingPreview.remove();
                }
                
                preview.className += ' file-preview';
                input.parentNode.appendChild(preview);
            }
        });
    });

    // Confirm delete actions
    var deleteButtons = document.querySelectorAll('[data-confirm-delete]');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(e) {
            var message = this.getAttribute('data-confirm-delete') || 'Are you sure you want to delete this item?';
            if (!confirm(message)) {
                e.preventDefault();
            }
        });
    });

    // Auto-refresh ongoing duties (every 30 seconds)
    if (window.location.pathname.includes('/dashboard')) {
        setInterval(function() {
            var ongoingDutyElement = document.querySelector('[data-ongoing-duty]');
            if (ongoingDutyElement) {
                // Update duration display for ongoing duties
                updateOngoingDutyDuration();
            }
        }, 30000);
    }

    // Mobile-specific enhancements
    function initMobileEnhancements() {
        if (window.innerWidth <= 768) {
            // Optimize touch interactions
            var buttons = document.querySelectorAll('.btn');
            buttons.forEach(function(button) {
                button.style.minHeight = '44px'; // Minimum touch target size
                button.style.minWidth = '44px';
            });

            // Add swipe gesture for mobile navigation
            var startX = 0;
            var startY = 0;
            
            document.addEventListener('touchstart', function(e) {
                startX = e.touches[0].clientX;
                startY = e.touches[0].clientY;
            });
            
            document.addEventListener('touchend', function(e) {
                var endX = e.changedTouches[0].clientX;
                var endY = e.changedTouches[0].clientY;
                var diffX = startX - endX;
                var diffY = startY - endY;
                
                // Swipe right to go back (only if horizontal swipe is dominant)
                if (Math.abs(diffX) > Math.abs(diffY) && diffX < -100) {
                    var backButton = document.querySelector('[data-back-button]');
                    if (backButton) {
                        backButton.click();
                    }
                }
            });

            // Add pull-to-refresh for kanban boards
            var kanbanBodies = document.querySelectorAll('.kanban-body');
            kanbanBodies.forEach(function(body) {
                var startY = 0;
                var pullDistance = 0;
                var isRefreshing = false;

                body.addEventListener('touchstart', function(e) {
                    if (body.scrollTop === 0) {
                        startY = e.touches[0].clientY;
                    }
                });

                body.addEventListener('touchmove', function(e) {
                    if (body.scrollTop === 0 && !isRefreshing) {
                        pullDistance = e.touches[0].clientY - startY;
                        if (pullDistance > 60) {
                            // Visual feedback for pull to refresh
                            body.style.transform = 'translateY(' + Math.min(pullDistance / 3, 20) + 'px)';
                        }
                    }
                });

                body.addEventListener('touchend', function(e) {
                    if (pullDistance > 60 && !isRefreshing) {
                        isRefreshing = true;
                        // Trigger refresh
                        setTimeout(function() {
                            window.location.reload();
                        }, 500);
                    }
                    body.style.transform = 'translateY(0)';
                    pullDistance = 0;
                });
            });
        }
    }

    // Call on load and resize
    initMobileEnhancements();
    window.addEventListener('resize', function() {
        setTimeout(initMobileEnhancements, 100);
    });

    // Progressive Web App (PWA) installation
    let deferredPrompt;
    
    window.addEventListener('beforeinstallprompt', function(e) {
        e.preventDefault();
        deferredPrompt = e;
        
        // Show install banner
        showInstallBanner();
    });
    
    function showInstallBanner() {
        var banner = document.createElement('div');
        banner.className = 'pwa-install-banner';
        banner.innerHTML = `
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <strong>Install Driver Portal</strong>
                    <br><small>Get quick access from your home screen</small>
                </div>
                <div>
                    <button class="btn btn-light btn-sm me-2" id="install-pwa">Install</button>
                    <button class="btn btn-outline-light btn-sm" id="dismiss-install">×</button>
                </div>
            </div>
        `;
        
        document.body.appendChild(banner);
        
        // Show banner with animation
        setTimeout(function() {
            banner.classList.add('show');
        }, 1000);
        
        // Handle install button click
        document.getElementById('install-pwa').addEventListener('click', function() {
            if (deferredPrompt) {
                deferredPrompt.prompt();
                deferredPrompt.userChoice.then(function(choiceResult) {
                    if (choiceResult.outcome === 'accepted') {
                        console.log('User accepted the install prompt');
                    }
                    deferredPrompt = null;
                    banner.remove();
                });
            }
        });
        
        // Handle dismiss button click
        document.getElementById('dismiss-install').addEventListener('click', function() {
            banner.remove();
        });
    }

    // Service Worker registration for PWA
    if ('serviceWorker' in navigator) {
        navigator.serviceWorker.register('/sw.js')
            .then(function(registration) {
                console.log('ServiceWorker registered:', registration);
            })
            .catch(function(error) {
                console.log('ServiceWorker registration failed:', error);
            });
    }
});

// Utility functions
function updateOngoingDutyDuration() {
    var durationElements = document.querySelectorAll('[data-start-time]');
    durationElements.forEach(function(element) {
        var startTime = new Date(element.getAttribute('data-start-time'));
        var now = new Date();
        var diff = now - startTime;
        var hours = Math.floor(diff / (1000 * 60 * 60));
        var minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
        element.textContent = hours + 'h ' + minutes + 'm';
    });
}

function formatCurrency(amount) {
    return '₹' + parseFloat(amount).toFixed(2);
}

function showNotification(message, type = 'info') {
    var alertClass = 'alert-' + type;
    var alert = document.createElement('div');
    alert.className = 'alert ' + alertClass + ' alert-dismissible fade show position-fixed';
    alert.style.top = '20px';
    alert.style.right = '20px';
    alert.style.zIndex = '9999';
    alert.style.minWidth = '300px';
    alert.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    document.body.appendChild(alert);
    
    // Auto-remove after 5 seconds
    setTimeout(function() {
        if (alert.parentNode) {
            alert.remove();
        }
    }, 5000);
}

// Revenue calculation for end duty form
function calculateDriverPay(totalRevenue) {
    var dailyTarget = 2250;
    var shareBelowTarget = 30; // percentage
    var shareAboveTarget = 70; // percentage
    
    if (totalRevenue <= dailyTarget) {
        return totalRevenue * (shareBelowTarget / 100);
    } else {
        var basePay = dailyTarget * (shareBelowTarget / 100);
        var surplus = totalRevenue - dailyTarget;
        var surplusPay = surplus * (shareAboveTarget / 100);
        return basePay + surplusPay;
    }
}

// Load more functionality for large lists
function loadMore(url, container, offset = 0, limit = 10) {
    fetch(url + '?offset=' + offset + '&limit=' + limit)
        .then(response => response.json())
        .then(data => {
            if (data.items && data.items.length > 0) {
                var containerElement = document.querySelector(container);
                data.items.forEach(item => {
                    var element = createListItem(item);
                    containerElement.appendChild(element);
                });
                
                // Show load more button if there are more items
                var loadMoreBtn = document.querySelector('.load-more-btn');
                if (data.has_more) {
                    loadMoreBtn.style.display = 'block';
                    loadMoreBtn.onclick = function() {
                        loadMore(url, container, offset + limit, limit);
                    };
                } else {
                    loadMoreBtn.style.display = 'none';
                }
            }
        })
        .catch(error => {
            console.error('Error loading more items:', error);
            showNotification('Error loading more items', 'danger');
        });
}

function createListItem(item) {
    // This would be implemented based on the specific item type
    var div = document.createElement('div');
    div.className = 'list-item';
    div.innerHTML = '<p>' + JSON.stringify(item) + '</p>';
    return div;
}

// Export functionality
function exportData(format, endpoint) {
    var url = endpoint + '?format=' + format;
    window.open(url, '_blank');
}

// Real-time updates using Server-Sent Events (if implemented)
function initializeSSE(endpoint) {
    if (typeof(EventSource) !== "undefined") {
        var source = new EventSource(endpoint);
        
        source.onmessage = function(event) {
            var data = JSON.parse(event.data);
            updateUI(data);
        };
        
        source.onerror = function(event) {
            console.error('SSE connection error:', event);
        };
        
        // Close connection when page is unloaded
        window.addEventListener('beforeunload', function() {
            source.close();
        });
    }
}

function updateUI(data) {
    // Update UI based on real-time data
    if (data.type === 'duty_update') {
        updateDutyStatus(data.duty);
    } else if (data.type === 'driver_approved') {
        showNotification('Driver ' + data.driver_name + ' has been approved!', 'success');
    }
}

function updateDutyStatus(duty) {
    var dutyElement = document.querySelector('[data-duty-id="' + duty.id + '"]');
    if (dutyElement) {
        var statusElement = dutyElement.querySelector('.duty-status');
        if (statusElement) {
            statusElement.innerHTML = '<span class="badge bg-' + 
                (duty.status === 'ongoing' ? 'success' : 'secondary') + '">' + 
                duty.status.charAt(0).toUpperCase() + duty.status.slice(1) + '</span>';
        }
    }
}

// Geolocation for duty tracking (future enhancement)
function getCurrentLocation() {
    return new Promise((resolve, reject) => {
        if (!navigator.geolocation) {
            reject(new Error('Geolocation is not supported'));
            return;
        }
        
        navigator.geolocation.getCurrentPosition(
            position => {
                resolve({
                    latitude: position.coords.latitude,
                    longitude: position.coords.longitude,
                    accuracy: position.coords.accuracy
                });
            },
            error => {
                reject(error);
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 300000 // 5 minutes
            }
        );
    });
}

// Analytics tracking (placeholder)
function trackEvent(category, action, label = null, value = null) {
    console.log('Analytics Event:', {
        category: category,
        action: action,
        label: label,
        value: value
    });
    
    // If Google Analytics or other analytics service is integrated:
    // gtag('event', action, {
    //     event_category: category,
    //     event_label: label,
    //     value: value
    // });
}

// Kanban Board Functionality
function initializeKanban() {
    const kanbanCards = document.querySelectorAll('.kanban-card');
    const kanbanColumns = document.querySelectorAll('.kanban-column');
    
    // Add hover effects and card animations
    kanbanCards.forEach(card => {
        card.addEventListener('mouseenter', function() {
            this.style.transform = 'translateY(-2px)';
        });
        
        card.addEventListener('mouseleave', function() {
            this.style.transform = 'translateY(0)';
        });
    });
    
    // Auto-refresh card counts
    updateKanbanCounts();
    
    // Add smooth scrolling for kanban columns
    kanbanColumns.forEach(column => {
        const body = column.querySelector('.kanban-body');
        if (body) {
            body.style.scrollBehavior = 'smooth';
        }
    });
}

function updateKanbanCounts() {
    const columns = {
        'pending': document.querySelectorAll('.kanban-card[data-driver-id]').length,
        'active': 0,
        'rejected': 0,
        'terminated': 0
    };
    
    // Count cards in each column
    document.querySelectorAll('.kanban-column').forEach((column, index) => {
        const cards = column.querySelectorAll('.kanban-card');
        const badge = column.querySelector('.badge');
        if (badge) {
            badge.textContent = cards.length;
        }
    });
}

// Enhanced form submission with loading states
function enhanceKanbanForms() {
    const forms = document.querySelectorAll('.kanban-card form');
    
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const button = this.querySelector('button[type="submit"]');
            if (button) {
                button.disabled = true;
                button.innerHTML = '<i class="fas fa-spinner fa-spin"></i>';
                
                // Re-enable after 3 seconds as fallback
                setTimeout(() => {
                    button.disabled = false;
                }, 3000);
            }
        });
    });
}

// Filter kanban cards
function filterKanbanCards(searchTerm) {
    const cards = document.querySelectorAll('.kanban-card');
    
    cards.forEach(card => {
        const nameElement = card.querySelector('h6');
        const phoneElement = card.querySelector('small');
        
        if (nameElement && phoneElement) {
            const name = nameElement.textContent.toLowerCase();
            const phone = phoneElement.textContent.toLowerCase();
            const matches = name.includes(searchTerm.toLowerCase()) || 
                          phone.includes(searchTerm.toLowerCase());
            
            card.style.display = matches ? 'block' : 'none';
        }
    });
    
    updateKanbanCounts();
}

// Compact view toggle
function toggleKanbanCompactView() {
    const kanbanBoard = document.querySelector('.kanban-board');
    if (kanbanBoard) {
        kanbanBoard.classList.toggle('compact-view');
    }
}

// Initialize kanban when page loads
document.addEventListener('DOMContentLoaded', function() {
    if (document.querySelector('.kanban-board')) {
        initializeKanban();
        enhanceKanbanForms();
    }
});

// Error handling
window.addEventListener('error', function(e) {
    console.error('JavaScript Error:', e.error);
    
    // Only show user-friendly error for critical errors
    if (e.error && e.error.message && e.error.message.includes('network')) {
        showNotification('Network error. Please check your connection.', 'warning');
    }
});

// Unhandled promise rejection handling
window.addEventListener('unhandledrejection', function(e) {
    console.error('Unhandled Promise Rejection:', e.reason);
    e.preventDefault();
});
