$(function() {
    var english = document.documentElement.lang === 'en';
    var showPasswordLabel = document.body.dataset.showPasswordLabel;
    var hidePasswordLabel = document.body.dataset.hidePasswordLabel;
    $('.field-wrapper-PasswordInput .form-control').each(function() {
        var $input = $(this);
        var $toggle = $('<button type="button" class="password-toggle"><i class="fa-solid fa-eye" aria-hidden="true"></i></button>');
        $toggle.attr({'aria-label': showPasswordLabel, title: showPasswordLabel});

        $input.after($toggle);
        $toggle.on('click', function() {
            var showPassword = $input.attr('type') === 'password';
            $input.attr('type', showPassword ? 'text' : 'password');
            var label = showPassword ? hidePasswordLabel : showPasswordLabel;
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
