// static/js/main.js

/**
 * ModernShop - Main JavaScript File
 * Handles interactive functionality with HTMX integration
 */

document.addEventListener('DOMContentLoaded', function () {
    // Hide Loader on Load
    const loader = document.getElementById('app-loader');
    if (loader) {
        // Minimum display time of 500ms to prevent flickering
        setTimeout(() => {
            loader.classList.add('hidden');
        }, 500);
    }

    // Initialize all components
    initHeroCarousel();
    initMobileMenu();
    // initSideCartDrawer(); // Removed
    initDropdowns();
    initAlerts();
    initQuantityInputs();
    initProductGallery();
    initTabs();
    initStarRating();
    initSearchSuggestions();
    initScrollAnimations();
    initHTMXListeners();
    initFilterSidebar();
});

/**
 * Side Cart Drawer
 */
function initSideCartDrawer() {
    const cartBtn = document.getElementById('cartBtn');
    const mobileCartLink = document.getElementById('mobileCartLink');
    const closeBtn = document.getElementById('closeSideCart');
    const drawer = document.getElementById('sideCartDrawer');
    const mobileDrawer = document.getElementById('mobileDrawer');

    // Create overlay if it doesn't exist (shared with mobile menu)
    let overlay = document.querySelector('.drawer-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.className = 'drawer-overlay';
        document.body.appendChild(overlay);
    }

    const openDrawer = () => {
        // Close mobile menu if open
        if (mobileDrawer && mobileDrawer.classList.contains('active')) {
            mobileDrawer.classList.remove('active');
        }

        drawer.classList.add('active');
        overlay.classList.add('active');
        document.body.style.overflow = 'hidden';

        // Load cart content if empty or stale
        loadCartContent();
    };

    const closeDrawer = () => {
        drawer.classList.remove('active');
        overlay.classList.remove('active');
        document.body.style.overflow = '';
    };

    // Load Cart Content via HTMX
    const loadCartContent = () => {
        htmx.ajax('GET', '/cart/mini/', {
            target: '#side-cart-content',
            swap: 'innerHTML'
        });
    };

    if (cartBtn) cartBtn.addEventListener('click', (e) => {
        e.preventDefault();
        openDrawer();
    });

    if (mobileCartLink) mobileCartLink.addEventListener('click', (e) => {
        e.preventDefault();
        openDrawer();
    });

    if (closeBtn) closeBtn.addEventListener('click', closeDrawer);

    // update overlay click to close both drawers
    // Note: existing overlay listener in initMobileMenu might conflict if not careful, 
    // but usually adding another listener is fine.
    overlay.addEventListener('click', () => {
        if (drawer.classList.contains('active')) {
            closeDrawer();
        }
    });

    // Listen for cart updates to open drawer automatically
    document.body.addEventListener('cartUpdated', function () {
        // Optional: Open drawer on add to cart?
        // openDrawer(); 
        // Just reload content for now if drawer is open
        if (drawer.classList.contains('active')) {
            loadCartContent();
        }
    });

    // Listen for openCartDrawer event (custom event)
    document.body.addEventListener('openCartDrawer', openDrawer);
}

/**
 * Modify addToCart to trigger drawer open
 */
function addToCart(productId, quantity = 1) {
    htmx.ajax('POST', `/cart/add/${productId}/`, {
        values: { quantity: quantity },
        target: '#side-cart-content', // Update side cart content directly
        swap: 'innerHTML'
    }).then(() => {
        // Dispatch event to open drawer
        document.body.dispatchEvent(new Event('openCartDrawer'));
    });
}

/**
 * Mobile Drawer Toggle & Navigation
 */
function initMobileMenu() {
    const menuBtn = document.getElementById('mobileMenuBtn');
    const closeBtn = document.getElementById('closeDrawer');
    const drawer = document.getElementById('mobileDrawer');

    // Create overlay if it doesn't exist
    let overlay = document.querySelector('.drawer-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.className = 'drawer-overlay';
        document.body.appendChild(overlay);
    }

    if (menuBtn && drawer) {
        const openDrawer = () => {
            drawer.classList.add('active');
            overlay.classList.add('active');
            document.body.style.overflow = 'hidden';
        };

        const closeDrawer = () => {
            drawer.classList.remove('active');
            overlay.classList.remove('active');
            document.body.style.overflow = '';
        };

        menuBtn.addEventListener('click', openDrawer);
        if (closeBtn) closeBtn.addEventListener('click', closeDrawer);
        overlay.addEventListener('click', closeDrawer);

        // Subcategory Accordion in Drawer
        const drawerToggles = drawer.querySelectorAll('.drawer-toggle');
        drawerToggles.forEach(toggle => {
            toggle.addEventListener('click', function (e) {
                e.stopPropagation();
                const item = this.closest('.drawer-item');
                item.classList.toggle('active');
            });
        });
    }
}

/**
 * Dropdown Menus
 */
function initDropdowns() {
    const dropdowns = document.querySelectorAll('.nav-dropdown');

    dropdowns.forEach(dropdown => {
        const toggle = dropdown.querySelector('.dropdown-toggle');
        const menu = dropdown.querySelector('.dropdown-menu');

        if (toggle && menu) {
            // Touch device support
            toggle.addEventListener('click', function (e) {
                if (window.innerWidth <= 768) {
                    e.preventDefault();
                    dropdown.classList.toggle('active');
                }
            });
        }
    });
}

/**
 * Filter Sidebar (Mobile)
 */
function initFilterSidebar() {
    const toggleBtn = document.getElementById('mobileFilterToggle');
    const closeBtn = document.getElementById('closeFilters');
    const sidebar = document.getElementById('filtersSidebar');
    const overlay = document.querySelector('.drawer-overlay');

    if (toggleBtn && sidebar) {
        const openSidebar = () => {
            sidebar.classList.add('active');
            if (overlay) overlay.classList.add('active');
            document.body.style.overflow = 'hidden';
        };

        const closeSidebar = () => {
            sidebar.classList.remove('active');
            if (overlay) overlay.classList.remove('active');
            document.body.style.overflow = '';
        };

        toggleBtn.addEventListener('click', openSidebar);

        if (closeBtn) {
            closeBtn.addEventListener('click', closeSidebar);
        }

        if (overlay) {
            overlay.addEventListener('click', closeSidebar);
        }

        // Sidebar click handling (close on background click if overlay not available)
        sidebar.addEventListener('click', (e) => {
            if (e.target === sidebar) closeSidebar();
        });
    }

    // Accordion Toggle for Filter Groups
    const groupHeaders = document.querySelectorAll('.filter-group-header');
    groupHeaders.forEach(header => {
        header.addEventListener('click', function () {
            const group = this.closest('.filter-group');
            group.classList.toggle('active');
        });
    });
}

/**
 * Alert/Message Dismissal
 */
function initAlerts() {
    const alerts = document.querySelectorAll('.alert');

    alerts.forEach(alert => {
        const closeBtn = alert.querySelector('.alert-close');

        if (closeBtn) {
            closeBtn.addEventListener('click', function () {
                alert.style.animation = 'slideOut 0.3s ease forwards';
                setTimeout(() => alert.remove(), 300);
            });
        }

        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alert.parentNode) {
                alert.style.animation = 'slideOut 0.3s ease forwards';
                setTimeout(() => alert.remove(), 300);
            }
        }, 5000);
    });
}

/**
 * Quantity Input Controls
 */
function initQuantityInputs() {
    document.querySelectorAll('.quantity-input-group').forEach(group => {
        const input = group.querySelector('.qty-input');
        const minusBtn = group.querySelector('.qty-minus');
        const plusBtn = group.querySelector('.qty-plus');

        if (input && minusBtn && plusBtn) {
            const min = parseInt(input.getAttribute('min')) || 1;
            const max = parseInt(input.getAttribute('max')) || 999;

            minusBtn.addEventListener('click', function () {
                let value = parseInt(input.value) || min;
                if (value > min) {
                    input.value = value - 1;
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                }
                updateButtonStates();
            });

            plusBtn.addEventListener('click', function () {
                let value = parseInt(input.value) || min;
                if (value < max) {
                    input.value = value + 1;
                    input.dispatchEvent(new Event('change', { bubbles: true }));
                }
                updateButtonStates();
            });

            input.addEventListener('change', function () {
                let value = parseInt(this.value) || min;
                value = Math.max(min, Math.min(max, value));
                this.value = value;
                updateButtonStates();
            });

            function updateButtonStates() {
                const value = parseInt(input.value);
                minusBtn.disabled = value <= min;
                plusBtn.disabled = value >= max;
            }

            updateButtonStates();
        }
    });
}

/**
 * Product Image Gallery
 */
function initProductGallery() {
    const mainImage = document.querySelector('.gallery-main .main-image');
    const thumbButtons = document.querySelectorAll('.thumb-btn');

    if (mainImage && thumbButtons.length > 0) {
        thumbButtons.forEach(btn => {
            btn.addEventListener('click', function () {
                // Update active state
                thumbButtons.forEach(b => b.classList.remove('active'));
                this.classList.add('active');

                // Update main image
                const newSrc = this.querySelector('img').src;
                mainImage.style.opacity = '0';

                setTimeout(() => {
                    mainImage.src = newSrc;
                    mainImage.style.opacity = '1';
                }, 150);
            });
        });

        // Keyboard navigation
        document.addEventListener('keydown', function (e) {
            if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
                const currentIndex = Array.from(thumbButtons).findIndex(
                    btn => btn.classList.contains('active')
                );

                let newIndex;
                if (e.key === 'ArrowLeft') {
                    newIndex = currentIndex > 0 ? currentIndex - 1 : thumbButtons.length - 1;
                } else {
                    newIndex = currentIndex < thumbButtons.length - 1 ? currentIndex + 1 : 0;
                }

                thumbButtons[newIndex].click();
            }
        });
    }
}

/**
 * Tabs Component
 */
function initTabs() {
    const tabContainers = document.querySelectorAll('.product-tabs');

    tabContainers.forEach(container => {
        const tabBtns = container.querySelectorAll('.tab-btn');
        const tabPanels = container.querySelectorAll('.tab-panel');

        tabBtns.forEach(btn => {
            btn.addEventListener('click', function () {
                const targetId = this.getAttribute('data-tab');

                // Update button states
                tabBtns.forEach(b => b.classList.remove('active'));
                this.classList.add('active');

                // Update panel visibility
                tabPanels.forEach(panel => {
                    panel.classList.remove('active');
                    if (panel.id === targetId) {
                        panel.classList.add('active');
                    }
                });
            });
        });
    });
}

/**
 * Star Rating Input
 */
function initStarRating() {
    const ratingInputs = document.querySelectorAll('.star-rating-input');

    ratingInputs.forEach(container => {
        const inputs = container.querySelectorAll('input[type="radio"]');
        const labels = container.querySelectorAll('label');

        labels.forEach(label => {
            label.addEventListener('click', function () {
                const rating = this.getAttribute('for').replace('star', '');
                console.log('Selected rating:', rating);
            });
        });
    });
}

/**
 * Search Suggestions
 */
function initSearchSuggestions() {
    const searchInput = document.querySelector('.search-input');
    const suggestionsContainer = document.getElementById('search-suggestions');

    if (searchInput && suggestionsContainer) {
        // Close suggestions when clicking outside
        document.addEventListener('click', function (e) {
            if (!searchInput.contains(e.target) && !suggestionsContainer.contains(e.target)) {
                suggestionsContainer.innerHTML = '';
            }
        });

        // Handle escape key
        searchInput.addEventListener('keydown', function (e) {
            if (e.key === 'Escape') {
                suggestionsContainer.innerHTML = '';
            }
        });
    }
}

/**
 * HTMX Event Listeners
 */
function initHTMXListeners() {
    // Update cart count after cart operations
    document.body.addEventListener('cartUpdated', function (e) {
        const cartCount = document.getElementById('cart-count');
        if (cartCount && e.detail) {
            cartCount.textContent = e.detail.count;

            // Toggle visibility matches
            if (e.detail.count > 0) {
                cartCount.style.display = 'flex';
                // Add animation class if items > 0
                const cartIcon = document.getElementById('cart-icon-link');
                if (cartIcon) cartIcon.classList.add('cart-animate');
            } else {
                cartCount.style.display = 'none';
                // Remove animation class if cart is empty
                const cartIcon = document.getElementById('cart-icon-link');
                if (cartIcon) cartIcon.classList.remove('cart-animate');
            }

            // Add animation to the badge itself
            cartCount.classList.add('badge-pulse');
            setTimeout(() => {
                cartCount.classList.remove('badge-pulse');
            }, 300);
        }
    });

    // Update wishlist count
    document.body.addEventListener('wishlistUpdated', function (e) {
        const wishlistCount = document.getElementById('wishlist-count');
        if (wishlistCount && e.detail) {
            wishlistCount.textContent = e.detail.count;
            if (e.detail.count > 0) {
                wishlistCount.style.display = 'flex';
                // Add pulse animation
                wishlistCount.classList.add('badge-pulse');
                setTimeout(() => {
                    wishlistCount.classList.remove('badge-pulse');
                }, 300);
            } else {
                wishlistCount.style.display = 'none';
            }
        }
    });

    // Show toast messages from HTMX responses
    document.body.addEventListener('showMessage', function (e) {
        if (e.detail) {
            showToast(e.detail.text, e.detail.type);
        }
    });

    // Listen for htmx custom events
    document.body.addEventListener('htmx:afterSwap', function (e) {
        // Reinitialize components after HTMX swaps
        initQuantityInputs();
        initAlerts();
    });

    // Handle loading states
    document.body.addEventListener('htmx:beforeRequest', function (e) {
        const target = e.detail.elt;
        if (target.classList.contains('btn')) {
            target.classList.add('loading');
            target.disabled = true;
        }
    });

    document.body.addEventListener('htmx:afterRequest', function (e) {
        const target = e.detail.elt;
        if (target.classList.contains('btn')) {
            target.classList.remove('loading');
            target.disabled = false;
        }
    });
}

/**
 * Toast Notification
 */
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
        <span>${message}</span>
        <button class="toast-close">&times;</button>
    `;

    container.appendChild(toast);

    // Close button
    toast.querySelector('.toast-close').addEventListener('click', function () {
        toast.style.animation = 'toastOut 0.3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    });

    // Auto-dismiss
    setTimeout(() => {
        if (toast.parentNode) {
            toast.style.animation = 'toastOut 0.3s ease forwards';
            setTimeout(() => toast.remove(), 300);
        }
    }, 4000);
}

/**
 * Side Cart Drawer
 */
function initSideCartDrawer() {
    const cartBtn = document.getElementById('cartBtn');
    const mobileCartLink = document.getElementById('mobileCartLink');
    const closeBtn = document.getElementById('closeSideCart');
    const drawer = document.getElementById('sideCartDrawer');
    const mobileDrawer = document.getElementById('mobileDrawer');

    // Create overlay if it doesn't exist (shared with mobile menu)
    let overlay = document.querySelector('.drawer-overlay');
    if (!overlay) {
        overlay = document.createElement('div');
        overlay.className = 'drawer-overlay';
        document.body.appendChild(overlay);
    }

    const openDrawer = () => {
        // Close mobile menu if open
        if (mobileDrawer && mobileDrawer.classList.contains('active')) {
            mobileDrawer.classList.remove('active');
        }

        drawer.classList.add('active');
        overlay.classList.add('active');
        document.body.style.overflow = 'hidden';

        // Load cart content if empty or stale
        loadCartContent();
    };

    const closeDrawer = () => {
        drawer.classList.remove('active');
        overlay.classList.remove('active');
        document.body.style.overflow = '';
    };

    // Load Cart Content via HTMX
    const loadCartContent = () => {
        htmx.ajax('GET', '/cart/mini/', {
            target: '#side-cart-content',
            swap: 'innerHTML'
        });
    };

    if (cartBtn) cartBtn.addEventListener('click', (e) => {
        e.preventDefault();
        openDrawer();
    });

    if (mobileCartLink) mobileCartLink.addEventListener('click', (e) => {
        e.preventDefault();
        openDrawer();
    });

    if (closeBtn) closeBtn.addEventListener('click', closeDrawer);

    // update overlay click to close both drawers
    overlay.addEventListener('click', () => {
        if (drawer.classList.contains('active')) {
            closeDrawer();
        }
    });

    // Listen for cart updates to open drawer automatically
    document.body.addEventListener('cartUpdated', function () {
        if (drawer.classList.contains('active')) {
            loadCartContent();
        }
    });

    // Listen for openCartDrawer event (custom event)
    document.body.addEventListener('openCartDrawer', openDrawer);
}



/**
 * Add to Cart with HTMX
 */
function addToCart(productId, quantity = 1) {
    htmx.ajax('POST', `/cart/add/${productId}/`, {
        values: { quantity: quantity },
        target: '#side-cart-content',
        swap: 'innerHTML'
    }).then(() => {
        // Dispatch event to open drawer
        document.body.dispatchEvent(new Event('openCartDrawer'));
    });
}

/**
 * Toggle Wishlist
 */
function toggleWishlist(productId) {
    htmx.ajax('POST', `/wishlist/toggle/${productId}/`, {
        target: `#wishlist-btn-${productId}`,
        swap: 'outerHTML'
    });
}

/**
 * Format Currency
 */
function formatCurrency(amount) {
    return new Intl.NumberFormat('en-IN', {
        style: 'currency',
        currency: 'INR',
        minimumFractionDigits: 2
    }).format(amount);
}

/**
 * Debounce Function
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

/**
 * Lazy Load Images
 */
function lazyLoadImages() {
    const images = document.querySelectorAll('img[data-src]');

    const imageObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                const img = entry.target;
                img.src = img.dataset.src;
                img.removeAttribute('data-src');
                observer.unobserve(img);
            }
        });
    });

    images.forEach(img => imageObserver.observe(img));
}

// Initialize lazy loading
if ('IntersectionObserver' in window) {
    lazyLoadImages();
}

/**
 * Smooth Scroll to Element
 */
function scrollToElement(selector) {
    const element = document.querySelector(selector);
    if (element) {
        element.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
}

/**
 * Copy to Clipboard
 */
function copyToClipboard(text) {
    navigator.clipboard.writeText(text).then(() => {
        showToast('Copied to clipboard!', 'success');
    }).catch(() => {
        showToast('Failed to copy', 'error');
    });
}

/**
 * Form Validation Helper
 */
function validateForm(formElement) {
    const inputs = formElement.querySelectorAll('input[required], select[required], textarea[required]');
    let isValid = true;

    inputs.forEach(input => {
        if (!input.value.trim()) {
            isValid = false;
            input.classList.add('error');
        } else {
            input.classList.remove('error');
        }
    });

    return isValid;
}

/**
 * Address Card Selection
 */
document.addEventListener('click', function (e) {
    const addressCard = e.target.closest('.address-card');
    if (addressCard) {
        const radio = addressCard.querySelector('input[type="radio"]');
        if (radio) {
            radio.checked = true;

            // Update visual selection
            document.querySelectorAll('.address-card').forEach(card => {
                card.classList.remove('selected');
            });
            addressCard.classList.add('selected');
        }
    }
});

/**
 * Shipping Method Selection
 */
document.addEventListener('click', function (e) {
    const shippingOption = e.target.closest('.shipping-option');
    if (shippingOption) {
        const radio = shippingOption.querySelector('input[type="radio"]');
        if (radio) {
            radio.checked = true;

            // Update visual selection
            document.querySelectorAll('.shipping-option').forEach(option => {
                option.classList.remove('selected');
            });
            shippingOption.classList.add('selected');

            // Trigger HTMX request if configured
            if (radio.hasAttribute('hx-post')) {
                htmx.trigger(radio, 'change');
            }
        }
    }
});

/**
 * Scroll Animations
 */
function initScrollAnimations() {
    const observerOptions = {
        threshold: 0.1,
        rootMargin: '0px 0px -50px 0px'
    };

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('animate-in');
                observer.unobserve(entry.target); // Only animate once
            }
        });
    }, observerOptions);

    document.querySelectorAll('.animate-on-scroll').forEach(el => {
        observer.observe(el);
    });
}

/**
 * Hero Carousel Logic
 */
function initHeroCarousel() {
    const carousel = document.getElementById('heroCarousel');
    if (!carousel) return;

    const slides = carousel.querySelectorAll('.carousel-slide');
    const prevBtn = document.getElementById('heroPrevBtn');
    const nextBtn = document.getElementById('heroNextBtn');
    const indicators = carousel.querySelectorAll('.indicator-dot');

    let currentSlide = 0;
    let slideInterval;
    const intervalTime = 5000; // 5 seconds

    function showSlide(index) {
        // Remove active class from current slide and indicator
        slides[currentSlide].classList.remove('active');
        indicators[currentSlide].classList.remove('active');

        // Update current slide index
        currentSlide = (index + slides.length) % slides.length;

        // Add active class to new slide and indicator
        slides[currentSlide].classList.add('active');
        indicators[currentSlide].classList.add('active');
    }

    function nextSlide() {
        showSlide(currentSlide + 1);
    }

    function prevSlide() {
        showSlide(currentSlide - 1);
    }

    function startAutoPlay() {
        stopAutoPlay();
        slideInterval = setInterval(nextSlide, intervalTime);
    }

    function stopAutoPlay() {
        if (slideInterval) {
            clearInterval(slideInterval);
        }
    }

    // Event Listeners
    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            nextSlide();
            startAutoPlay();
        });
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            prevSlide();
            startAutoPlay();
        });
    }

    indicators.forEach((dot, index) => {
        dot.addEventListener('click', () => {
            showSlide(index);
            startAutoPlay();
        });
    });

    // Pause on hover
    carousel.addEventListener('mouseenter', stopAutoPlay);
    carousel.addEventListener('mouseleave', startAutoPlay);

    // Initial start
    startAutoPlay();

    // Touch support for mobile
    let touchStartX = 0;
    let touchEndX = 0;

    carousel.addEventListener('touchstart', e => {
        touchStartX = e.changedTouches[0].screenX;
    }, { passive: true });

    carousel.addEventListener('touchend', e => {
        touchEndX = e.changedTouches[0].screenX;
        handleSwipe();
    }, { passive: true });

    function handleSwipe() {
        const swipeThreshold = 50;
        if (touchEndX < touchStartX - swipeThreshold) {
            nextSlide();
            startAutoPlay();
        } else if (touchEndX > touchStartX + swipeThreshold) {
            prevSlide();
            startAutoPlay();
        }
    }
}

// Add CSS animation for toast out
const style = document.createElement('style');
style.textContent = `
    @keyframes toastOut {
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    @keyframes slideOut {
        to {
            transform: translateX(100%);
            opacity: 0;
        }
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.2); }
    }
    
    .pulse {
        animation: pulse 0.3s ease;
    }
    
    .btn.loading {
        position: relative;
        color: transparent !important;
    }
    
    .btn.loading::after {
        content: '';
        position: absolute;
        width: 16px;
        height: 16px;
        top: 50%;
        left: 50%;
        margin: -8px 0 0 -8px;
        border: 2px solid rgba(255,255,255,0.3);
        border-top-color: #fff;
        border-radius: 50%;
        animation: spin 0.8s linear infinite;
    }
`;
document.head.appendChild(style);

/**
 * Wholesale Logic
 */
function switchPricingMode(mode) {
    const b2cBox = document.getElementById('b2c-mode-box');
    const wholesaleBox = document.getElementById('wholesale-mode-box');
    const qtyInput = document.querySelector('.qty-input');

    if (!b2cBox || !wholesaleBox) return;

    if (mode === 'wholesale') {
        const isWholesaler = document.body.getAttribute('data-is-wholesaler') === 'true';

        if (!isWholesaler) {
            showWholesalePrompt();
            return;
        }

        b2cBox.classList.remove('active');
        wholesaleBox.classList.add('active');

        // Update MOQ if wholesale selected
        if (qtyInput) {
            const moqText = wholesaleBox.querySelector('.moq-label').textContent;
            const moqMatch = moqText.match(/\d+/);
            if (moqMatch) {
                const moq = parseInt(moqMatch[0]);
                if (parseInt(qtyInput.value) < moq) {
                    qtyInput.value = moq;
                    qtyInput.setAttribute('min', moq);
                    // Update button states if possible
                    if (typeof initQuantityInputs === 'function') initQuantityInputs();
                }
            }
        }
    } else {
        b2cBox.classList.add('active');
        wholesaleBox.classList.remove('active');
        if (qtyInput) {
            qtyInput.setAttribute('min', 1);
            if (typeof initQuantityInputs === 'function') initQuantityInputs();
        }
    }
}

function handleWholesaleClick(productId, moq) {
    // This is called from the product card
    const isWholesaler = document.body.getAttribute('data-is-wholesaler') === 'true';

    if (!isWholesaler) {
        showWholesalePrompt();
    } else {
        window.location.href = `/product/${productId}/?mode=wholesale`;
    }
}

function showWholesalePrompt() {
    showToast('Please register as a wholesaler to access bulk pricing.', 'info');
    setTimeout(() => {
        if (confirm('Would you like to register as a wholesaler now?')) {
            window.location.href = '/register/?tab=wholesaler';
        }
    }, 1000);
}
