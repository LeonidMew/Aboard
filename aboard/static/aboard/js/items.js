document.addEventListener('DOMContentLoaded', function() {
    var cards = document.querySelectorAll('.item-card');
    cards.forEach(function(card) {
        card.addEventListener('click', function(e) {
            var link = card.querySelector('.item-card-link');
            if (link && !e.target.closest('.action-button')) {
                window.location.href = link.href;
            }
        });
    });
});
