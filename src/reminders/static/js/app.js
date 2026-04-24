// Client-side JavaScript for Reminders application
// Progressive enhancement - works without JS

document.addEventListener('DOMContentLoaded', function() {
    // Setup search functionality
    setupSearch();
    
    // Setup create reminder form
    setupCreateForm();
    
    // Setup quick-add date chips
    setupQuickAddChips();
    
    // Setup priority segmented control
    setupPrioritySegmented();
    
    // Setup complete buttons
    setupCompleteButtons();
    
    // Setup snooze functionality
    setupSnoozeDropdowns();
    
    // Setup edit modal
    setupEditModal();
    
    // Setup delete buttons
    setupDeleteButtons();
});

/**
 * Setup search functionality with keyboard shortcut and auto-focus
 */
function setupSearch() {
    const searchInput = document.getElementById('search-input');
    if (!searchInput) return;

    // Auto-focus search input when a query is active (to make editing easy)
    if (searchInput.value) {
        searchInput.focus();
        // Place cursor at end of input
        searchInput.setSelectionRange(searchInput.value.length, searchInput.value.length);
    }

    // '/' key focuses search input (common shortcut, e.g. GitHub, YouTube)
    document.addEventListener('keydown', function(e) {
        // Don't trigger if user is already typing in an input or textarea
        const activeTag = document.activeElement ? document.activeElement.tagName : '';
        if (activeTag === 'INPUT' || activeTag === 'TEXTAREA' || activeTag === 'SELECT') {
            return;
        }

        if (e.key === '/') {
            e.preventDefault();
            searchInput.focus();
        }
    });

    // Escape key clears search when input is focused
    searchInput.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            if (searchInput.value) {
                // If there's a query, navigate to clean dashboard
                window.location.href = '/';
            } else {
                // If empty, just blur the input
                searchInput.blur();
            }
        }
    });
}

/**
 * Setup create reminder form with AJAX submission
 */
function setupCreateForm() {
    const form = document.getElementById('create-form');
    if (!form) return;

    form.addEventListener('submit', async function(e) {
        e.preventDefault();

        const content = document.getElementById('content').value;
        const dueDate = document.getElementById('due_date').value;
        const priority = document.getElementById('priority').value;

        const payload = { content };
        if (dueDate) {
            payload.due_date = dueDate;
        }
        if (priority && priority !== 'NORMAL') {
            payload.priority = priority;
        }

        try {
            const response = await fetch('/reminders', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(payload),
            });

            if (response.ok) {
                showToast('Reminder created successfully!', 'success');
                form.reset();
                // Reload page to show new reminder
                setTimeout(() => location.reload(), 1000);
            } else {
                const error = await response.json();
                showToast('Failed to create reminder: ' + error.detail, 'error');
            }
        } catch (error) {
            showToast('Network error: ' + error.message, 'error');
        }
    });
}

/**
 * Format a Date as YYYY-MM-DD for input[type=date]
 */
function formatDateForInput(date) {
    const yyyy = date.getFullYear();
    const mm = String(date.getMonth() + 1).padStart(2, '0');
    const dd = String(date.getDate()).padStart(2, '0');
    return `${yyyy}-${mm}-${dd}`;
}

/**
 * Get next occurrence of a given weekday (0=Sun, 1=Mon, ..., 5=Fri)
 */
function getNextWeekday(targetDay) {
    const today = new Date();
    const currentDay = today.getDay();
    let daysAhead = targetDay - currentDay;
    if (daysAhead <= 0) {
        daysAhead += 7;
    }
    const result = new Date(today);
    result.setDate(today.getDate() + daysAhead);
    return result;
}

/**
 * Get next working day (skip weekends)
 */
function getNextWorkingDay() {
    const today = new Date();
    const currentDay = today.getDay();
    let daysAhead = 1;
    if (currentDay === 5) {
        // Friday -> Monday
        daysAhead = 3;
    } else if (currentDay === 6) {
        // Saturday -> Monday
        daysAhead = 2;
    }
    const result = new Date(today);
    result.setDate(today.getDate() + daysAhead);
    return result;
}

/**
 * Calculate date based on snooze-style strategy
 */
function calculateDateByStrategy(strategy) {
    switch (strategy) {
        case 'next_working_day':
            return getNextWorkingDay();
        case 'early_next_week':
            return getNextWeekday(1); // Monday
        case 'mid_next_week':
            return getNextWeekday(3); // Wednesday
        case 'end_of_next_week':
            return getNextWeekday(5); // Friday
        default:
            return null;
    }
}

/**
 * Setup quick-add date chips to set the due date field
 */
function setupQuickAddChips() {
    const chips = document.querySelectorAll('.quick-add-row .chip');
    const dueDateInput = document.getElementById('due_date');
    if (!dueDateInput) return;

    // Pre-populate with Early Next Week (Monday) - the default
    const defaultDate = getNextWeekday(1);
    dueDateInput.value = formatDateForInput(defaultDate);

    chips.forEach(chip => {
        chip.addEventListener('click', function() {
            let targetDate;

            if (this.dataset.days !== undefined) {
                // Simple offset from today
                const days = parseInt(this.dataset.days, 10);
                targetDate = new Date();
                targetDate.setDate(targetDate.getDate() + days);
            } else if (this.dataset.strategy) {
                targetDate = calculateDateByStrategy(this.dataset.strategy);
            }

            if (targetDate) {
                dueDateInput.value = formatDateForInput(targetDate);
            }

            // Toggle active state on chips
            chips.forEach(c => c.classList.remove('chip--active'));
            this.classList.add('chip--active');
        });
    });

    // Clear active state if user manually changes due date
    dueDateInput.addEventListener('input', function() {
        chips.forEach(c => c.classList.remove('chip--active'));
    });
}

/**
 * Setup priority segmented control
 */
function setupPrioritySegmented() {
    const segBtns = document.querySelectorAll('.priority-segmented .seg-btn');
    const hiddenInput = document.getElementById('priority');
    if (!hiddenInput) return;

    segBtns.forEach(btn => {
        btn.addEventListener('click', function() {
            segBtns.forEach(b => b.classList.remove('seg-btn--active'));
            this.classList.add('seg-btn--active');
            hiddenInput.value = this.dataset.value;
        });
    });
}

/**
 * Setup complete buttons with AJAX
 */
function setupCompleteButtons() {
    const completeButtons = document.querySelectorAll('.complete-btn');
    
    completeButtons.forEach(button => {
        button.addEventListener('click', async function() {
            const reminderId = this.dataset.reminderId;
            
            try {
                const response = await fetch(`/reminders/${reminderId}/complete`, {
                    method: 'POST',
                });

                if (response.ok) {
                    showToast('Reminder completed!', 'success');
                    // Remove the reminder item from DOM
                    const reminderItem = this.closest('.reminder-item');
                    reminderItem.style.opacity = '0';
                    setTimeout(() => reminderItem.remove(), 300);
                } else {
                    const error = await response.json();
                    showToast('Failed to complete reminder: ' + error.detail, 'error');
                }
            } catch (error) {
                showToast('Network error: ' + error.message, 'error');
            }
        });
    });
}

/**
 * Setup snooze dropdown menus
 */
function setupSnoozeDropdowns() {
    const snoozeToggles = document.querySelectorAll('.snooze-toggle');

    function isSnoozeClick(event) {
        if (event.composedPath) {
            return event.composedPath().some(el => {
                return el instanceof Element && (
                    el.classList.contains('snooze-menu') ||
                    el.classList.contains('snooze-dropdown')
                );
            });
        }
        return Boolean(event.target.closest('.snooze-menu, .snooze-dropdown'));
    }

    function shouldKeepMenuOpen(event) {
        if (isSnoozeClick(event)) {
            return true;
        }
        const activeElement = document.activeElement;
        if (activeElement && activeElement.classList && activeElement.classList.contains('snooze-date-picker')) {
            return true;
        }
        return false;
    }

    function clearSnoozeActive() {
        document.querySelectorAll('.reminder-item.snooze-active').forEach(item => {
            item.classList.remove('snooze-active');
        });
    }

    function closeAllMenus() {
        document.querySelectorAll('.snooze-menu').forEach(menu => {
            menu.style.display = 'none';
        });
        clearSnoozeActive();
    }

    function handleOutsideClose(event) {
        if (shouldKeepMenuOpen(event)) {
            return;
        }
        closeAllMenus();
    }
    
    snoozeToggles.forEach(toggle => {
        toggle.addEventListener('click', function(e) {
            e.stopPropagation();
            const menu = this.nextElementSibling;
            const reminderItem = this.closest('.reminder-item');
            
            // Close other menus and clear elevated cards
            document.querySelectorAll('.snooze-menu').forEach(m => {
                if (m !== menu) m.style.display = 'none';
            });
            clearSnoozeActive();
            
            // Toggle this menu and elevate parent card
            const isOpening = menu.style.display === 'none';
            menu.style.display = isOpening ? 'block' : 'none';
            if (isOpening && reminderItem) {
                reminderItem.classList.add('snooze-active');
            }
        });
    });

    // Close menus when clicking outside (Safari-safe: fallback for touch/mouse)
    const outsideEvents = ('PointerEvent' in window)
        ? ['pointerdown']
        : ['mousedown', 'touchstart'];
    outsideEvents.concat(['click']).forEach(eventName => {
        document.addEventListener(eventName, handleOutsideClose);
    });

    // Prevent menu interactions from bubbling
    document.querySelectorAll('.snooze-menu').forEach(menu => {
        ['pointerdown', 'mousedown', 'touchstart', 'click'].forEach(eventName => {
            menu.addEventListener(eventName, function(e) {
                e.stopPropagation();
            });
        });
    });

    // Prevent date picker interactions from bubbling (extra protection for native date picker UI)
    document.querySelectorAll('.snooze-date-picker').forEach(picker => {
        ['pointerdown', 'mousedown', 'touchstart', 'click'].forEach(eventName => {
            picker.addEventListener(eventName, function(e) {
                e.stopPropagation();
            });
        });
        picker.addEventListener('focusin', function() {
            const menu = this.closest('.snooze-menu');
            if (menu) {
                menu.style.display = 'block';
            }
        });
    });

    // Setup snooze option buttons
    const snoozeOptions = document.querySelectorAll('.snooze-option');
    
    snoozeOptions.forEach(button => {
        button.addEventListener('click', async function(e) {
            e.stopPropagation();
            
            const reminderId = this.dataset.reminderId;
            const strategy = this.dataset.strategy;
            
            const payload = { strategy };
            
            // If specific date strategy, get the date from picker
            if (strategy === 'specific_date') {
                const datePicker = this.closest('.snooze-custom').querySelector('.snooze-date-picker');
                const specificDate = datePicker.value;
                
                if (!specificDate) {
                    showToast('Please select a date', 'error');
                    return;
                }
                
                payload.specific_date = specificDate;
            }
            
            try {
                const response = await fetch(`/reminders/${reminderId}/snooze`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(payload),
                });

                if (response.ok) {
                    showToast('Reminder snoozed!', 'success');
                    // Reload page to show updated reminder
                    setTimeout(() => location.reload(), 1000);
                } else {
                    const error = await response.json();
                    showToast('Failed to snooze reminder: ' + error.detail, 'error');
                }
            } catch (error) {
                showToast('Network error: ' + error.message, 'error');
            }
        });
    });
}

/**
 * Setup inline edit functionality
 */
function setupEditModal() {
    const reminderItems = document.querySelectorAll('.reminder-item');
    
    reminderItems.forEach(item => {
        const viewMode = item.querySelector('.reminder-view-mode');
        const editMode = item.querySelector('.reminder-edit-mode');
        const editBtn = item.querySelector('.edit-btn');
        const cancelBtn = item.querySelector('.cancel-edit-btn');
        const saveBtn = item.querySelector('.save-edit-btn');
        const contentInput = item.querySelector('.edit-content-input');
        const priorityBtns = item.querySelectorAll('.reminder-edit-mode .seg-btn');
        
        if (!viewMode || !editMode || !editBtn) return;
        
        let currentPriority = item.dataset.reminderPriority;
        
        /**
         * Switch to edit mode
         */
        function enterEditMode() {
            viewMode.style.display = 'none';
            editMode.style.display = 'block';
            contentInput.focus();
            contentInput.setSelectionRange(contentInput.value.length, contentInput.value.length);
        }
        
        /**
         * Switch back to view mode
         */
        function exitEditMode() {
            editMode.style.display = 'none';
            viewMode.style.display = 'flex';
            // Reset content to original
            contentInput.value = item.dataset.reminderContent;
            // Reset priority buttons
            currentPriority = item.dataset.reminderPriority;
            priorityBtns.forEach(btn => {
                btn.classList.toggle('seg-btn--active', btn.dataset.value === currentPriority);
            });
        }
        
        /**
         * Save changes
         */
        async function saveChanges() {
            const reminderId = item.dataset.reminderId;
            const content = contentInput.value.trim();
            
            if (!content) {
                showToast('Content cannot be empty', 'error');
                return;
            }
            
            const payload = {
                content: content,
                priority: currentPriority
            };
            
            // Disable buttons during save
            saveBtn.disabled = true;
            cancelBtn.disabled = true;
            saveBtn.textContent = 'Saving...';
            
            try {
                const response = await fetch(`/reminders/${reminderId}`, {
                    method: 'PUT',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(payload),
                });
                
                if (response.ok) {
                    const data = await response.json();
                    
                    // Update the item data attributes
                    item.dataset.reminderContent = data.content;
                    item.dataset.reminderPriority = data.priority;
                    
                    // Update the displayed text
                    const textEl = item.querySelector('.reminder-text');
                    // For simplicity, reload to get proper linkification
                    // In a more complex app, we'd re-render the content
                    
                    // Update priority classes
                    item.classList.remove('priority-high', 'priority-low');
                    if (data.priority === 'HIGH') {
                        item.classList.add('priority-high');
                    } else if (data.priority === 'LOW') {
                        item.classList.add('priority-low');
                    }
                    
                    showToast('Reminder updated!', 'success');
                    
                    // Reload to get properly linkified content
                    setTimeout(() => location.reload(), 500);
                } else {
                    const error = await response.json();
                    showToast('Failed to update: ' + error.detail, 'error');
                }
            } catch (error) {
                showToast('Network error: ' + error.message, 'error');
            } finally {
                saveBtn.disabled = false;
                cancelBtn.disabled = false;
                saveBtn.textContent = 'Save';
            }
        }
        
        // Edit button click
        editBtn.addEventListener('click', enterEditMode);
        
        // Cancel button click
        cancelBtn.addEventListener('click', exitEditMode);
        
        // Save button click
        saveBtn.addEventListener('click', saveChanges);
        
        // Priority button clicks
        priorityBtns.forEach(btn => {
            btn.addEventListener('click', function() {
                priorityBtns.forEach(b => b.classList.remove('seg-btn--active'));
                this.classList.add('seg-btn--active');
                currentPriority = this.dataset.value;
            });
        });
        
        // Escape key to cancel
        contentInput.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                exitEditMode();
            }
            // Ctrl/Cmd + Enter to save
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                e.preventDefault();
                saveChanges();
            }
        });
    });
}

/**
 * Setup delete buttons with AJAX and confirmation
 */
function setupDeleteButtons() {
    const deleteButtons = document.querySelectorAll('.delete-btn');
    
    deleteButtons.forEach(button => {
        button.addEventListener('click', async function() {
            const reminderId = this.dataset.reminderId;
            
            // Show confirmation dialog
            if (!confirm('Are you sure you want to delete this reminder? This action cannot be undone.')) {
                return;
            }
            
            try {
                const response = await fetch(`/reminders/${reminderId}`, {
                    method: 'DELETE',
                });

                if (response.ok || response.status === 204) {
                    showToast('Reminder deleted!', 'success');
                    // Remove the reminder item from DOM with fade animation
                    const reminderItem = this.closest('.reminder-item');
                    reminderItem.style.opacity = '0';
                    setTimeout(() => reminderItem.remove(), 300);
                } else {
                    const error = await response.json();
                    showToast('Failed to delete reminder: ' + error.detail, 'error');
                }
            } catch (error) {
                showToast('Network error: ' + error.message, 'error');
            }
        });
    });
}

/**
 * Show toast notification
 * @param {string} message - Message to display
 * @param {string} type - Type of toast (success, error, info)
 */
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;

    container.appendChild(toast);

    // Auto-remove after 3 seconds
    setTimeout(() => {
        toast.style.opacity = '0';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}
