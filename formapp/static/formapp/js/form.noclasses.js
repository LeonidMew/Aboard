$(document).ready(function() {
    
    // Set focus to first form field on page load
    $('form input[type="text"]:visible:first, form input[type="email"]:visible:first, form input[type="password"]:visible:first').first().focus();
    
    // Add show/hide password toggle for password fields
    $('input[type="password"]').each(function() {
        var $input = $(this);
        
        // Skip if already has toggle button
        if ($input.next('.password-toggle').length) {
            return;
        }
        
        // Wrap input in relative container if not already
        if ($input.parent().css('position') !== 'relative') {
            $input.wrap('<div style="position: relative;"></div>');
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
    
    // Initialize Flatpickr for date inputs
    if (typeof flatpickr !== 'undefined') {
        $('input[type="date"], input[type="datetime-local"]').each(function() {
            var $input = $(this);
            
            // Check if already initialized
            if ($input.hasClass('flatpickr-input')) {
                return;
            }
            
            flatpickr(this, {
                locale: 'ru',
                dateFormat: 'Y-m-d',
                enableTime: $input.attr('type') === 'datetime-local',
                timeFormat: 'H:i',
                showMonths: 1,
                disableMobile: false,
                onChange: function(selectedDates, dateStr, instance) {
                    // Clear error and mark as valid when date is selected
                    var $field = $(instance.element);
                    $field.removeClass('invalid').addClass('valid');
                    $field.closest('form').find('[id*="error"], [class*="error"]').text('');
                },
                onClose: function(selectedDates, dateStr, instance) {
                    // Validate on close
                    var $field = $(instance.element);
                    setTimeout(function() {
                        if ($field.val()) {
                            $field.removeClass('invalid').addClass('valid');
                            $field.closest('form').find('[id*="error"], [class*="error"]').text('');
                        }
                    }, 100);
                }
            });
        });
        
        // Keep our CSS background icon for date inputs
        $('input[type="date"], input[type="datetime-local"]').css({
            'background-image': 'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'20\' height=\'20\' viewBox=\'0 0 24 24\' fill=\'none\' stroke=\'%237c8fb8\' stroke-width=\'2\' stroke-linecap=\'round\' stroke-linejoin=\'round\'%3E%3Crect x=\'3\' y=\'4\' width=\'18\' height=\'18\' rx=\'2\' ry=\'2\'%3E%3C/rect%3E%3Cline x1=\'16\' y1=\'2\' x2=\'16\' y2=\'6\'%3E%3C/line%3E%3Cline x1=\'8\' y1=\'2\' x2=\'8\' y2=\'6\'%3E%3C/line%3E%3Cline x1=\'3\' y1=\'10\' x2=\'21\' y2=\'10\'%3E%3C/line%3E%3C/svg%3E")',
            'background-repeat': 'no-repeat',
            'background-position': 'right 14px center',
            'padding-right': '45px',
            'cursor': 'pointer'
        });
    }
    
    // Smooth focus animation for inputs
    $('input[type="text"], input[type="email"], input[type="password"], input[type="number"], textarea').on('focus', function() {
        $(this).closest('div').addClass('focused');
    }).on('blur', function() {
        $(this).closest('div').removeClass('focused');
    });
    
    // NumberInput validation using HTML5 validity API
    $('input[type="number"]').on('blur', function() {
        var $field = $(this);
        var value = $field.val().trim();
        
        // Find error div - first try to find in same field-wrapper as the input
        var $wrapper = $field.closest('div[class*="field-wrapper"], div[class*="Number"]');
        var $errorDiv = $wrapper.find('[class*="error"], [id*="error"]').first();
        
        // If not found in wrapper, try sibling after input's parent
        if (!$errorDiv.length) {
            $errorDiv = $field.parent().next('[class*="error"], [id*="error"]').first();
        }
        
        // Fallback: find first error div in form
        if (!$errorDiv.length) {
            $errorDiv = $field.closest('form').find('[class*="error"], [id*="error"]').first();
        }
        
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
    
    // Validate required fields on blur - only show error if empty
    $('input[required], textarea[required], select[required]').not('input[type="number"], input[type="email"], input[type="url"], input[type="password"]').on('blur', function() {
        var $field = $(this);
        var value = $field.val().trim();
        
        // Find error div - first try to find in same field-wrapper as the input
        var $wrapper = $field.closest('div[class*="field-wrapper"]');
        var $errorDiv = $wrapper.find('[class*="error"], [id*="error"]').first();
        
        // If not found in wrapper, try sibling after input's parent
        if (!$errorDiv.length) {
            $errorDiv = $field.parent().next('[class*="error"], [id*="error"]').first();
        }
        
        // Fallback: find first error div in form
        if (!$errorDiv.length) {
            $errorDiv = $field.closest('form').find('[class*="error"], [id*="error"]').first();
        }
        
        if (!value) {
            $field.addClass('invalid').removeClass('valid');
            if ($errorDiv.length) {
                $errorDiv.text('Это поле обязательно для заполнения');
            }
        } else {
            $field.removeClass('invalid').addClass('valid');
            if ($errorDiv.length) {
                $errorDiv.text('');
            }
        }
    });
    
    // Email validation using HTML5 validity API
    $('input[type="email"]').on('blur', function() {
        var email = $(this).val();
        var $field = $(this);
        
        // Find error div - first try to find in same field-wrapper as the input
        var $wrapper = $field.closest('div[class*="field-wrapper"], div[class*="Email"]');
        var $errorDiv = $wrapper.find('[class*="error"], [id*="error"]').first();
        
        // If not found in wrapper, try sibling after input's parent
        if (!$errorDiv.length) {
            $errorDiv = $field.parent().next('[class*="error"], [id*="error"]').first();
        }
        
        // Fallback: find first error div in form
        if (!$errorDiv.length) {
            $errorDiv = $field.closest('form').find('[class*="error"], [id*="error"]').first();
        }
        
        // Check HTML5 validity
        var validity = $field[0].validity;
        
        // Check if field is empty
        if (validity.valueMissing) {
            $field.removeClass('valid').addClass('invalid');
            if ($errorDiv.length) {
                $errorDiv.text('Это поле обязательно для заполнения');
            }
            return;
        }
        
        // Check if email format is invalid
        if (validity.typeMismatch) {
            $field.addClass('invalid').removeClass('valid');
            if ($errorDiv.length) {
                $errorDiv.text('Неверный формат email');
            }
            return;
        }
        
        // Valid email
        $field.removeClass('invalid').addClass('valid');
        if ($errorDiv.length) {
            $errorDiv.text('');
        }
    });
    
    // URL validation
    $('input[type="url"]').on('blur', function() {
        var url = $(this).val();
        var $field = $(this);
        
        // Find error div - first try to find in same field-wrapper as the input
        var $wrapper = $field.closest('div[class*="field-wrapper"], div[class*="URL"]');
        var $errorDiv = $wrapper.find('[class*="error"], [id*="error"]').first();
        
        // If not found in wrapper, try sibling after input's parent
        if (!$errorDiv.length) {
            $errorDiv = $field.parent().next('[class*="error"], [id*="error"]').first();
        }
        
        // Fallback: find first error div in form
        if (!$errorDiv.length) {
            $errorDiv = $field.closest('form').find('[class*="error"], [id*="error"]').first();
        }
        
        var urlRegex = /^https?:\/\/.+/;

        // First check if required field is empty
        if (!url || !url.trim()) {
            if ($field.prop('required')) {
                $field.addClass('invalid').removeClass('valid');
                if ($errorDiv.length) {
                    $errorDiv.text('Это поле обязательно для заполнения');
                }
            }
            return;
        }

        if (!urlRegex.test(url)) {
            $field.addClass('invalid').removeClass('valid');
            if ($errorDiv.length) {
                $errorDiv.text('URL должен начинаться с http:// или https://');
            }
        } else {
            $field.removeClass('invalid').addClass('valid');
            if ($errorDiv.length) {
                $errorDiv.text('');
            }
        }
    });
    
    // File input - show filename when selected
    $('input[type="file"]').on('change', function() {
        var fileName = $(this).val().split('\\').pop();
        if (fileName) {
            $(this).closest('div').find('label').addClass('file-selected');
        }
    });
    
    // Form submission with validation
    $('form').on('submit', function(e) {
        var isValid = true;
        var firstInvalidField = null;

        // Validate required fields
        $(this).find('input[required], textarea[required], select[required]').each(function() {
            var $field = $(this);
            var value = $field.val().trim();
            
            // Find error div - first try to find in same field-wrapper as the input
            var $wrapper = $field.closest('div[class*="field-wrapper"]');
            var $errorDiv = $wrapper.find('[class*="error"], [id*="error"]').first();
            
            // If not found in wrapper, try sibling after input's parent
            if (!$errorDiv.length) {
                $errorDiv = $field.parent().next('[class*="error"], [id*="error"]').first();
            }
            
            // Fallback: find first error div in form
            if (!$errorDiv.length) {
                $errorDiv = $field.closest('form').find('[class*="error"], [id*="error"]').first();
            }
            
            if (!value) {
                isValid = false;
                $field.addClass('invalid').removeClass('valid');
                if ($errorDiv.length) {
                    $errorDiv.text('Это поле обязательно для заполнения');
                }
                if (!firstInvalidField) {
                    firstInvalidField = $field;
                }
            } else {
                $field.removeClass('invalid').addClass('valid');
                if ($errorDiv.length) {
                    $errorDiv.text('');
                }
            }
        });

        if (!isValid) {
            e.preventDefault();
            if (firstInvalidField) {
                $('html, body').animate({
                    scrollTop: firstInvalidField.offset().top - 100
                }, 500);
            }
        }
    });
    
    // Add ripple effect on button click
    $('button[type="submit"], input[type="submit"]').on('click', function(e) {
        var $button = $(this);
        var ripple = $('<span class="ripple"></span>');
        
        var rect = this.getBoundingClientRect();
        var size = Math.max(rect.width, rect.height);
        var x = e.clientX - rect.left - size / 2;
        var y = e.clientY - rect.top - size / 2;
        
        ripple.css({
            width: size + 'px',
            height: size + 'px',
            left: x + 'px',
            top: y + 'px',
            position: 'absolute',
            borderRadius: '50%',
            background: 'rgba(255, 255, 255, 0.5)',
            transform: 'scale(0)',
            animation: 'checkbox-ripple-animation 0.6s ease-out',
            pointerEvents: 'none'
        });
        
        $button.css('position', 'relative');
        $button.append(ripple);
        
        setTimeout(function() {
            ripple.remove();
        }, 600);
    });
    
    // Add character counter for textarea with bio/about me
    $('textarea').on('input', function() {
        var length = $(this).val().length;
        // Visual feedback for length
        if (length > 500) {
            $(this).css('border-color', '#f56565');
        } else if (length > 300) {
            $(this).css('border-color', '#ecc94b');
        } else {
            $(this).css('border-color', '');
        }
    });
    
    // Checkbox/Radio hover effects enhancement
    $('label:has(input[type="checkbox"]), label:has(input[type="radio"])').on('mouseenter', function() {
        $(this).css('transform', 'translateX(5px)');
    }).on('mouseleave', function() {
        $(this).css('transform', 'translateX(0)');
    });
    
    // Auto-format date inputs display
    $('input[type="date"]').on('focus', function() {
        $(this).attr('type', 'date');
    }).on('blur', function() {
        $(this).attr('type', 'text');
    });
    
    // Number input spinners styling
    $('input[type="number"]').on('wheel', function() {
        $(this).blur();
    });
    
    // Smooth scroll for error navigation
    $('[id*="error"], [class*="error"]').on('DOMSubtreeModified', function() {
        if ($(this).is(':visible') && $(this).text()) {
            $('html, body').animate({
                scrollTop: $(this).closest('form').offset().top - 100
            }, 300);
        }
    });
    
    // Add success animation on valid form submission
    $('form').on('submit', function() {
        $(this).find('button[type="submit"], input[type="submit"]').html('✓ Отправлено').css('background', 'linear-gradient(135deg, #48bb78 0%, #38a169 100%)');
    });
    
});
