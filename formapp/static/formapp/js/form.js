$(document).ready(function() {
    
    // Set focus to first form field on page load
    $('.form-tag .form-control:visible:first').focus();
    
    // Add show/hide password toggle for PasswordInput fields
    $('.field-wrapper-PasswordInput .form-control').each(function() {
        var $input = $(this);
        
        // Skip if already has toggle button
        if ($input.next('.password-toggle').length) {
            return;
        }
        
        // Create toggle button
        var $toggleBtn = $(`
            <button type="button" class="password-toggle" aria-label="Показать пароль" title="Показать пароль">
                <svg class="eye-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                    <circle cx="12" cy="12" r="3"></circle>
                </svg>
            </button>
        `);
        
        // Insert after input
        $input.after($toggleBtn);
        
        // Toggle password visibility
        $toggleBtn.on('click', function() {
            var type = $input.attr('type') === 'password' ? 'text' : 'password';
            $input.attr('type', type);
            
            // Update icon and label
            if (type === 'text') {
                $toggleBtn.attr('aria-label', 'Скрыть пароль').attr('title', 'Скрыть пароль');
                $toggleBtn.find('svg').html(`
                    <path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19m-6.72-1.07a3 3 0 1 1-4.24-4.24"></path>
                    <line x1="1" y1="1" x2="23" y2="23"></line>
                `);
            } else {
                $toggleBtn.attr('aria-label', 'Показать пароль').attr('title', 'Показать пароль');
                $toggleBtn.find('svg').html(`
                    <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>
                    <circle cx="12" cy="12" r="3"></circle>
                `);
            }
        });
    });
    
    // Initialize Flatpickr for all DateInput fields
    if (typeof flatpickr !== 'undefined') {
        $('.field-wrapper-DateInput .form-control').each(function() {
            var $input = $(this);
            
            // Check if already initialized
            if ($input.hasClass('flatpickr-input')) {
                return;
            }
            
            flatpickr(this, {
                locale: 'ru',
                dateFormat: 'Y-m-d',
                yearRange: {
                    min: 1900,
                    max: 2100
                },
                showMonths: 1,
                disableMobile: false,
                onChange: function(selectedDates, dateStr, instance) {
                    // Clear error and mark as valid when date is selected
                    var $field = $(instance.element);
                    $field.removeClass('invalid').addClass('valid');
                    $field.closest('.field-wrapper').find('.form-field-error').text('');
                },
                onClose: function(selectedDates, dateStr, instance) {
                    // Validate on close
                    var $field = $(instance.element);
                    setTimeout(function() {
                        if ($field.val()) {
                            $field.removeClass('invalid').addClass('valid');
                            $field.closest('.field-wrapper').find('.form-field-error').text('');
                        }
                    }, 100);
                }
            });
        });
        
        // Keep our CSS background icon
        $('.field-wrapper-DateInput .form-control').css({
            'background-image': 'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'20\' height=\'20\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'%237c8fb8\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'%3E%3Crect x=\'3\' y=\'4\' width=\'18\' height=\'18\' rx=\'2\' ry=\'2\'%3E%3C/rect%3E%3Cline x1=\'16\' y1=\'2\' x2=\'16\' y2=\'6\'%3E%3C/line%3E%3Cline x1=\'8\' y1=\'2\' x2=\'8\' y2=\'6\'%3E%3C/line%3E%3Cline x1=\'3\' y1=\'10\' x2=\'21\' y2=\'10\'%3E%3C/line%3E%3C/svg%3E")',
            'background-repeat': 'no-repeat',
            'background-position': 'right 14px center',
            'padding-right': '45px',
            'cursor': 'pointer'
        });
    }
    
    // CheckboxSelectMultiple - mark long options for full width
    $('.field-wrapper-CheckboxSelectMultiple .form-field-CheckboxSelectMultiple .form-control > div').each(function() {
        var $div = $(this);
        var $label = $div.find('label');
        var labelText = $label.contents().filter(function() {
            return this.nodeType === 3;
        }).text().trim();
        
        // If text is longer than 20 characters, mark as long option
        if (labelText.length > 20) {
            $div.addClass('long-option');
        }
    });
    
    // RadioSelect - mark long options for full width
    $('.field-wrapper-RadioSelect .form-field-RadioSelect .form-control > div').each(function() {
        var $div = $(this);
        var $label = $div.find('label');
        var labelText = $label.contents().filter(function() {
            return this.nodeType === 3;
        }).text().trim();
        
        // If text is longer than 20 characters, mark as long option
        if (labelText.length > 20) {
            $div.addClass('long-option');
        }
    });
    
    // Custom checkbox animation for CheckboxInput
    $('.form-field-CheckboxInput input[type="checkbox"]').on('change', function() {
        var $checkbox = $(this);
        var $label = $checkbox.closest('label');
        
        if ($checkbox.is(':checked')) {
            $label.css('transform', 'scale(1.02)');
            setTimeout(function() {
                $label.css('transform', 'scale(1)');
            }, 150);
        }
    });
    
    // Add ripple effect on checkbox click
    $('.form-field-CheckboxInput input[type="checkbox"]').on('click', function(e) {
        var $checkbox = $(this);
        var ripple = $('<span class="checkbox-ripple"></span>');
        
        var rect = this.getBoundingClientRect();
        var size = Math.max(rect.width, rect.height) * 2;
        var x = e.clientX - rect.left - size / 2;
        var y = e.clientY - rect.top - size / 2;
        
        ripple.css({
            width: size + 'px',
            height: size + 'px',
            left: x + 'px',
            top: y + 'px',
            position: 'absolute',
            borderRadius: '50%',
            background: 'rgba(124, 143, 184, 0.3)',
            transform: 'scale(0)',
            animation: 'checkbox-ripple-animation 0.4s ease-out',
            pointerEvents: 'none'
        });
        
        $checkbox.css('position', 'relative');
        $checkbox.append(ripple);
        
        setTimeout(function() {
            ripple.remove();
        }, 400);
    });
    
    // Smooth focus animation for inputs
    $('.form-control').on('focus', function() {
        $(this).closest('.field-wrapper').addClass('focused');
    }).on('blur', function() {
        $(this).closest('.field-wrapper').removeClass('focused');
    });
    
    // NumberInput validation using HTML5 validity API
    $('.field-wrapper-NumberInput .form-control').on('blur', function() {
        var $field = $(this);
        var value = $field.val().trim();
        var $errorDiv = $field.closest('.field-wrapper').find('.form-field-error');
        
        // Check HTML5 validity - badInput means user typed non-numeric chars
        var isBadInput = $field[0].validity.badInput;
        
        // If browser detected bad input (non-numeric chars in number field)
        if (isBadInput) {
            $field.addClass('invalid').removeClass('valid');
            if ($errorDiv.length) {
                $errorDiv.text('Введите корректное число');
            }
            return;
        }
        
        // If field has value, validate number format
        if (value) {
            var isNumber = /^-?\d*\.?\d+$/.test(value);
            if (!isNumber) {
                $field.addClass('invalid').removeClass('valid');
                if ($errorDiv.length) {
                    $errorDiv.text('Введите корректное число');
                }
                return;
            }
        }
        
        // If empty and required
        if (!value && $field.prop('required')) {
            $field.addClass('invalid').removeClass('valid');
            if ($errorDiv.length) {
                $errorDiv.text('Это поле обязательно для заполнения');
            }
            return;
        }
        
        // Valid number or empty non-required
        $field.removeClass('invalid').addClass('valid');
        if ($errorDiv.length) {
            $errorDiv.text('');
        }
    });
    
    // General validation for all other required fields (excluding NumberInput)
    $('.form-control[required]').filter(function() {
        return $(this).closest('.field-wrapper-NumberInput').length === 0;
    }).on('blur', function() {
        validateField($(this));
    });
    
    // Email validation
    $('.field-wrapper-EmailInput .form-control').on('blur', function() {
        const email = $(this).val();
        
        // Skip if empty and not required
        if (!email || !email.trim()) {
            if ($(this).prop('required')) {
                showError($(this), 'Это поле обязательно для заполнения');
            } else {
                clearError($(this));
            }
            return;
        }
        
        // Then validate format
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(email)) {
            showError($(this), 'Неверный формат email');
        } else {
            clearError($(this));
        }
    });
    
    // URL validation
    $('.field-wrapper-URLInput .form-control').on('blur', function() {
        const url = $(this).val();
        const urlRegex = /^https?:\/\/.+/;

        if (url && !urlRegex.test(url)) {
            showError($(this), 'URL должен начинаться с http:// или https://');
        } else {
            clearError($(this));
        }
    });

    // File input - show filename when selected
    $('input[type="file"]').on('change', function() {
        const fileName = $(this).val().split('\\').pop();
        if (fileName) {
            $(this).closest('.field-wrapper').find('label').addClass('file-selected');
        }
    });
    
    // Form submission with animation
    $('.form-tag').on('submit', function(e) {
        let isValid = true;
        
        requiredFields.each(function() {
            if (!validateField($(this))) {
                isValid = false;
            }
        });
        
        // Check rating is selected
        const ratingSelected = $('input[name="rating"]:checked').length > 0;
        if (!ratingSelected) {
            isValid = false;
            alert('Пожалуйста, оцените сервис');
        }
        
        if (!isValid) {
            e.preventDefault();
            $('html, body').animate({
                scrollTop: $('.form-control.invalid').first().offset().top - 100
            }, 500);
        }
    });
    
    // Helper function to validate a field
    function validateField($field) {
        const value = $field.val().trim();
        const isRequired = $field.prop('required');
        
        if (isRequired && !value) {
            showError($field, 'Это поле обязательно для заполнения');
            return false;
        } else {
            clearError($field);
            return true;
        }
    }
    
    // Helper function to show error
    function showError($field, message) {
        $field.addClass('invalid').removeClass('valid');
        const $errorDiv = $field.closest('.field-wrapper').find('.form-field-error');
        if ($errorDiv.length) {
            $errorDiv.text(message);
        }
    }

    // Helper function to clear error
    function clearError($field) {
        $field.removeClass('invalid').addClass('valid');
        const $errorDiv = $field.closest('.field-wrapper').find('.form-field-error');
        if ($errorDiv.length) {
            $errorDiv.text('');
        }

        if ($field.val().trim()) {
            $field.addClass('valid');
        } else {
            $field.removeClass('valid');
        }
    }
    
    // Add placeholder animations effect
    $('input[type="text"], input[type="email"], input[type="url"], textarea').each(function() {
        const $this = $(this);
        const placeholder = $this.attr('placeholder');
        
        if (placeholder) {
            $this.on('focus', function() {
                $this.attr('data-placeholder', placeholder);
            }).on('blur', function() {
                $this.removeAttr('data-placeholder');
            });
        }
    });
    
    // Checkbox/Radio hover effects enhancement
    $('.form-field-CheckboxSelectMultiple label, .form-field-RadioSelect label').on('mouseenter', function() {
        $(this).css('transform', 'translateX(5px)');
    }).on('mouseleave', function() {
        $(this).css('transform', 'translateX(0)');
    });
    
    // Auto-format date inputs display
    $('.field-wrapper-DateInput .form-control').on('focus', function() {
        $(this).attr('type', 'date');
    }).on('blur', function() {
        $(this).attr('type', 'text');
    });
    
    // Number input spinners styling
    $('input[type="number"]').on('wheel', function() {
        $(this).blur();
    });

    // Smooth scroll for error navigation
    $('.form-field-error').on('DOMSubtreeModified', function() {
        if ($(this).is(':visible') && $(this).text()) {
            $('html, body').animate({
                scrollTop: $(this).closest('.field-wrapper').offset().top - 100
            }, 300);
        }
    });
    
    // Add success animation on valid form submission
    $('.form-tag').on('submit', function() {
        $('button[type="submit"]').html('✓ Отправлено').css('background', 'linear-gradient(135deg, #48bb78 0%, #38a169 100%)');
    });
    
});
