// STACS - Main JavaScript File

// Global utilities
const STACS = {
    // Show loading overlay
    showLoading: function() {
        document.getElementById('loading-overlay').style.display = 'flex';
    },
    
    // Hide loading overlay
    hideLoading: function() {
        document.getElementById('loading-overlay').style.display = 'none';
    },
    
    // Show toast notification
    showToast: function(message, type = 'info', duration = 5000) {
        const container = document.getElementById('toast-container');
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        
        const icon = this.getToastIcon(type);
        toast.innerHTML = `
            <i class="${icon}"></i>
            <span>${message}</span>
            <button onclick="this.parentElement.remove()" style="background: none; border: none; color: inherit; cursor: pointer; margin-left: auto;">
                <i class="fas fa-times"></i>
            </button>
        `;
        
        container.appendChild(toast);
        
        // Auto remove after duration
        setTimeout(() => {
            if (toast.parentElement) {
                toast.remove();
            }
        }, duration);
    },
    
    // Get icon for toast type
    getToastIcon: function(type) {
        const icons = {
            success: 'fas fa-check-circle',
            warning: 'fas fa-exclamation-triangle',
            error: 'fas fa-times-circle',
            info: 'fas fa-info-circle'
        };
        return icons[type] || icons.info;
    },
    
    // Make API request
    api: async function(url, options = {}) {
        try {
            this.showLoading();
            
            const defaultOptions = {
                headers: {
                    'Content-Type': 'application/json',
                }
            };
            
            const response = await axios({
                url: url,
                ...defaultOptions,
                ...options
            });
            
            return response.data;
        } catch (error) {
            console.error('API Error:', error);
            
            if (error.response) {
                this.showToast(
                    error.response.data.message || 'An error occurred',
                    'error'
                );
            } else {
                this.showToast('Network error occurred', 'error');
            }
            
            throw error;
        } finally {
            this.hideLoading();
        }
    },
    
    // Confirm dialog
    confirm: function(message, callback) {
        if (confirm(message)) {
            callback();
        }
    },
    
    // Format date
    formatDate: function(date) {
        return new Date(date).toLocaleDateString();
    },
    
    // Format time
    formatTime: function(time) {
        return new Date(`1970-01-01T${time}`).toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit'
        });
    }
};

// Form utilities
const FormUtils = {
    // Serialize form data
    serialize: function(form) {
        const formData = new FormData(form);
        const data = {};
        
        for (let [key, value] of formData.entries()) {
            if (data[key]) {
                if (Array.isArray(data[key])) {
                    data[key].push(value);
                } else {
                    data[key] = [data[key], value];
                }
            } else {
                data[key] = value;
            }
        }
        
        return data;
    },
    
    // Validate form
    validate: function(form) {
        const inputs = form.querySelectorAll('[required]');
        let isValid = true;
        
        inputs.forEach(input => {
            if (!input.value.trim()) {
                input.classList.add('error');
                isValid = false;
            } else {
                input.classList.remove('error');
            }
        });
        
        return isValid;
    },
    
    // Reset form
    reset: function(form) {
        form.reset();
        const errorInputs = form.querySelectorAll('.error');
        errorInputs.forEach(input => input.classList.remove('error'));
    }
};

// Table utilities
const TableUtils = {
    // Add search functionality to table
    addSearch: function(tableId, searchInputId) {
        const table = document.getElementById(tableId);
        const searchInput = document.getElementById(searchInputId);
        
        if (!table || !searchInput) return;
        
        searchInput.addEventListener('input', function() {
            const filter = this.value.toLowerCase();
            const rows = table.querySelectorAll('tbody tr');
            
            rows.forEach(row => {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(filter) ? '' : 'none';
            });
        });
    },
    
    // Add sorting to table
    addSorting: function(tableId) {
        const table = document.getElementById(tableId);
        if (!table) return;
        
        const headers = table.querySelectorAll('th[data-sort]');
        
        headers.forEach(header => {
            header.style.cursor = 'pointer';
            header.addEventListener('click', () => {
                this.sortTable(table, header.dataset.sort);
            });
        });
    },
    
    // Sort table by column
    sortTable: function(table, column) {
        const tbody = table.querySelector('tbody');
        const rows = Array.from(tbody.querySelectorAll('tr'));
        
        const sortedRows = rows.sort((a, b) => {
            const aValue = a.querySelector(`td[data-${column}]`)?.textContent || '';
            const bValue = b.querySelector(`td[data-${column}]`)?.textContent || '';
            
            return aValue.localeCompare(bValue);
        });
        
        tbody.innerHTML = '';
        sortedRows.forEach(row => tbody.appendChild(row));
    }
};

// Timetable utilities
const TimetableUtils = {
    // Initialize drag and drop for timetable
    initDragDrop: function(timetableId) {
        const timetable = document.getElementById(timetableId);
        if (!timetable) return;
        
        const cells = timetable.querySelectorAll('.class-slot');
        
        cells.forEach(cell => {
            // Make occupied cells draggable
            if (cell.classList.contains('occupied')) {
                cell.draggable = true;
                cell.classList.add('draggable');
            }
            
            // Add drag event listeners
            cell.addEventListener('dragstart', this.handleDragStart);
            cell.addEventListener('dragover', this.handleDragOver);
            cell.addEventListener('drop', this.handleDrop);
            cell.addEventListener('dragend', this.handleDragEnd);
            
            // Add click events
            cell.addEventListener('dblclick', this.handleDoubleClick);
            cell.addEventListener('click', this.handleClick);
        });
    },
    
    // Handle drag start
    handleDragStart: function(e) {
        e.dataTransfer.setData('text/plain', JSON.stringify({
            day: this.dataset.day,
            period: this.dataset.period,
            content: this.innerHTML
        }));
        this.style.opacity = '0.5';
    },
    
    // Handle drag over
    handleDragOver: function(e) {
        e.preventDefault();
        this.classList.add('drag-over');
    },
    
    // Handle drop
    handleDrop: function(e) {
        e.preventDefault();
        this.classList.remove('drag-over');
        
        const data = JSON.parse(e.dataTransfer.getData('text/plain'));
        const sourceCell = document.querySelector(`[data-day="${data.day}"][data-period="${data.period}"]`);
        
        // Swap content
        const tempContent = this.innerHTML;
        this.innerHTML = data.content;
        sourceCell.innerHTML = tempContent;
        
        // Update classes
        if (data.content.trim()) {
            this.classList.add('occupied');
            sourceCell.classList.remove('occupied');
        }
        
        // Validate move
        TimetableUtils.validateMove(this, sourceCell);
    },
    
    // Handle drag end
    handleDragEnd: function(e) {
        this.style.opacity = '1';
        document.querySelectorAll('.drag-over').forEach(cell => {
            cell.classList.remove('drag-over');
        });
    },
    
    // Handle double click (delete)
    handleDoubleClick: function(e) {
        if (this.classList.contains('occupied')) {
            STACS.confirm('Remove this class?', () => {
                this.innerHTML = '';
                this.classList.remove('occupied');
                this.classList.remove('warning');
                this.classList.remove('error');
            });
        }
    },
    
    // Handle click (add class)
    handleClick: function(e) {
        if (!this.classList.contains('occupied')) {
            // Show add class modal or form
            TimetableUtils.showAddClassModal(this);
        }
    },
    
    // Validate move for clashes
    validateMove: function(targetCell, sourceCell) {
        // This would check for teacher/classroom clashes
        // Implementation depends on the timetable data structure
        console.log('Validating move...', targetCell, sourceCell);
    },
    
    // Show add class modal
    showAddClassModal: function(cell) {
        // Implementation for adding new class
        console.log('Show add class modal for', cell);
    },
    
    // Check for clashes
    checkClashes: function(timetableData) {
        const clashes = [];
        // Implementation for clash detection
        return clashes;
    }
};

// File upload utilities
const FileUtils = {
    // Handle file upload
    uploadFile: function(file, url, onProgress = null) {
        return new Promise((resolve, reject) => {
            const formData = new FormData();
            formData.append('file', file);
            
            const xhr = new XMLHttpRequest();
            
            xhr.upload.addEventListener('progress', (e) => {
                if (e.lengthComputable && onProgress) {
                    const percentComplete = (e.loaded / e.total) * 100;
                    onProgress(percentComplete);
                }
            });
            
            xhr.addEventListener('load', () => {
                if (xhr.status === 200) {
                    resolve(JSON.parse(xhr.responseText));
                } else {
                    reject(new Error('Upload failed'));
                }
            });
            
            xhr.addEventListener('error', () => {
                reject(new Error('Upload error'));
            });
            
            xhr.open('POST', url);
            xhr.send(formData);
        });
    },
    
    // Download file
    downloadFile: function(url, filename) {
        const link = document.createElement('a');
        link.href = url;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    },
    
    // Read Excel file
    readExcelFile: function(file) {
        return new Promise((resolve, reject) => {
            const reader = new FileReader();
            
            reader.onload = function(e) {
                try {
                    // This would require a library like SheetJS
                    // For now, just resolve with file data
                    resolve(e.target.result);
                } catch (error) {
                    reject(error);
                }
            };
            
            reader.onerror = function() {
                reject(new Error('File reading failed'));
            };
            
            reader.readAsArrayBuffer(file);
        });
    }
};

// Initialize application
document.addEventListener('DOMContentLoaded', function() {
    // Add fade-in animation to main content
    const mainContent = document.querySelector('.main-content');
    if (mainContent) {
        mainContent.classList.add('fade-in');
    }
    
    // Initialize dropdown menus
    const dropdowns = document.querySelectorAll('.nav-dropdown');
    dropdowns.forEach(dropdown => {
        const toggle = dropdown.querySelector('.dropdown-toggle');
        const menu = dropdown.querySelector('.dropdown-menu');
        
        if (toggle && menu) {
            toggle.addEventListener('click', (e) => {
                e.preventDefault();
                menu.style.display = menu.style.display === 'flex' ? 'none' : 'flex';
            });
            
            // Close dropdown when clicking outside
            document.addEventListener('click', (e) => {
                if (!dropdown.contains(e.target)) {
                    menu.style.display = 'none';
                }
            });
        }
    });
    
    // Initialize form validation
    const forms = document.querySelectorAll('form');
    forms.forEach(form => {
        form.addEventListener('submit', function(e) {
            if (!FormUtils.validate(this)) {
                e.preventDefault();
                STACS.showToast('Please fill in all required fields', 'warning');
            }
        });
    });
    
    // Initialize tables
    const tables = document.querySelectorAll('table[data-searchable]');
    tables.forEach(table => {
        const searchInput = document.querySelector(`input[data-table="${table.id}"]`);
        if (searchInput) {
            TableUtils.addSearch(table.id, searchInput.id);
        }
        
        if (table.hasAttribute('data-sortable')) {
            TableUtils.addSorting(table.id);
        }
    });
    
    // Initialize timetables
    const timetables = document.querySelectorAll('.timetable[data-editable]');
    timetables.forEach(timetable => {
        TimetableUtils.initDragDrop(timetable.id);
    });
});

// Export for global use
window.STACS = STACS;
window.FormUtils = FormUtils;
window.TableUtils = TableUtils;
window.TimetableUtils = TimetableUtils;
window.FileUtils = FileUtils;
