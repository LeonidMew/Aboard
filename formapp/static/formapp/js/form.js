$(function() {
    $('.field-wrapper-PasswordInput .form-control').each(function() {
        var $input = $(this);
        var $toggle = $('<button type="button" class="password-toggle" aria-label="Показать пароль" title="Показать пароль"><i class="fa-solid fa-eye" aria-hidden="true"></i></button>');

        $input.after($toggle);
        $toggle.on('click', function() {
            var showPassword = $input.attr('type') === 'password';
            $input.attr('type', showPassword ? 'text' : 'password');
            $toggle.attr('aria-label', showPassword ? 'Скрыть пароль' : 'Показать пароль');
            $toggle.attr('title', showPassword ? 'Скрыть пароль' : 'Показать пароль');
            $toggle.find('i').attr('class', showPassword ? 'fa-solid fa-eye-slash' : 'fa-solid fa-eye');
        });
    });

    if (typeof flatpickr !== 'undefined') {
        $('.field-wrapper-DateInput .form-control').each(function() {
            flatpickr(this, {
                locale: 'ru',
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
