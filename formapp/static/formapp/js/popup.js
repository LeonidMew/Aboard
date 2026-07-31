// popup.js
function showPopup(message, callback) {
    $('#popup-message').text(message);
    $('#popup-overlay').addClass('visible');

    $('#popup-confirm').off('click').on('click', function() {
        $('#popup-overlay').removeClass('visible');
        if (callback) callback(true);
    });

    $('#popup-cancel').off('click').on('click', function() {
        $('#popup-overlay').removeClass('visible');
        if (callback) callback(false);
    });
}

function showInfoPopup(message) {
    $('#popup-message').text(message);
    $('#popup-cancel').hide();
    $('#popup-confirm').text('ОК');
    $('#popup-overlay').addClass('visible');

    $('#popup-confirm').off('click').on('click', function() {
        $('#popup-overlay').removeClass('visible');
        $('#popup-cancel').show();
        $('#popup-confirm').text('Да');
    });
}
