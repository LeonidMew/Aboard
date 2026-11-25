$(function() {
    var english = document.documentElement.lang === 'en';
    $('.field-wrapper-PasswordInput .form-control').each(function() {
        var $input = $(this);
        var showLabel = english ? 'Show password' : 'Показать пароль';
        var $toggle = $('<button type="button" class="password-toggle"><i class="fa-solid fa-eye" aria-hidden="true"></i></button>');
        $toggle.attr({'aria-label': showLabel, title: showLabel});

        $input.after($toggle);
        $toggle.on('click', function() {
            var showPassword = $input.attr('type') === 'password';
            $input.attr('type', showPassword ? 'text' : 'password');
            var label = showPassword
                ? (english ? 'Hide password' : 'Скрыть пароль')
                : (english ? 'Show password' : 'Показать пароль');
            $toggle.attr('aria-label', label);
            $toggle.attr('title', label);
            $toggle.find('i').attr('class', showPassword ? 'fa-solid fa-eye-slash' : 'fa-solid fa-eye');
        });
    });

    if (typeof flatpickr !== 'undefined') {
        $('.field-wrapper-DateInput .form-control').each(function() {
            flatpickr(this, {
                locale: english ? 'default' : 'ru',
                dateFormat: 'Y-m-d',
                disableMobile: false
            });
        });
    }

    $('.form-tag').on('submit', function(event) {
        if (!this.checkValidity()) {
            event.preventDefault();
            event.stopPropagation();
        }
        $(this).addClass('was-validated');
    });
});
