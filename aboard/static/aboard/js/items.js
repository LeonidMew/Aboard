document.addEventListener('DOMContentLoaded', function() {
    var cards = document.querySelectorAll('.item-card-link');
    cards.forEach(function(card) {
        card.addEventListener('click', function(e) {
            var href = card.dataset.href;
            if (href && !e.target.closest('.action-button')) {
                window.location.href = href;
            }
        });
    });
});
