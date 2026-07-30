// table.js
document.addEventListener('DOMContentLoaded', function() {
    
    // Make table rows with a 'data-href' attribute clickable
    // Note: This uses jQuery, as it's already included in the project's base.html
    if (typeof jQuery !== 'undefined') {
        $('tr[data-href]').on('click', function(e) {
            // Ckeck if the click was on an action button, if so, don't redirect the row.
            if (!$(e.target).closest('.action-button').length) {
                window.location = $(this).data('href');
            }
        });

        $('.confirm-action').on('click', function(event) {
            event.preventDefault();
            var message = $(this).data('confirm');
            var url = $(this).attr('href');
            
            showPopup(message, function(confirmed) {
                if (confirmed) {
                    window.location.href = url;
                }
            });
        });
    }
});
