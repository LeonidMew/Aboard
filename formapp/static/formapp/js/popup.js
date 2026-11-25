(function() {
    var modalElement = document.getElementById('popup-overlay');
    var messageElement = document.getElementById('popup-message');
    var confirmButton = document.getElementById('popup-confirm');
    var cancelButton = document.getElementById('popup-cancel');
    var confirmHandler = null;
    var cancelHandler = null;

    function modal() {
        return bootstrap.Modal.getOrCreateInstance(modalElement);
    }

    function resetButtons() {
        confirmButton.textContent = modalElement.dataset.confirmLabel || 'Да';
        cancelButton.hidden = false;
    }

    window.showPopup = function(message, callback) {
        resetButtons();
        messageElement.textContent = message;
        confirmHandler = function() {
            if (callback) callback(true);
        };
        cancelHandler = function() {
            if (callback) callback(false);
        };
        modal().show();
    };

    window.showInfoPopup = function(message) {
        resetButtons();
        messageElement.textContent = message;
        confirmButton.textContent = 'ОК';
        cancelButton.hidden = true;
        confirmHandler = null;
        cancelHandler = null;
        modal().show();
    };

    confirmButton.addEventListener('click', function() {
        modal().hide();
        if (confirmHandler) confirmHandler();
    });

    cancelButton.addEventListener('click', function() {
        modal().hide();
        if (cancelHandler) cancelHandler();
    });

    modalElement.addEventListener('hidden.bs.modal', resetButtons);
})();
