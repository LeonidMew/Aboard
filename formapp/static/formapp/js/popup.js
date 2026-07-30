// popup.js
function showPopup(message, callback) {
    $('#popup-message').text(message);
    $('#popup-overlay').addClass('visible');

    $('#popup-confirm').off('click').on('click', function() {
        $('#popup-overlay').removeClass('visible');
        callback(true);
    });

    $('#popup-cancel').off('click').on('click', function() {
        $('#popup-overlay').removeClass('visible');
        callback(false);
    });
}
