document.addEventListener('DOMContentLoaded', function() {
    document.querySelectorAll('.item-card-link').forEach(function(card) {
        function openCard(event) {
            if (!event.target.closest('a, button')) {
                window.location.href = card.dataset.href;
            }
        }

        card.addEventListener('click', openCard);
        card.addEventListener('keydown', function(event) {
            if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                openCard(event);
            }
        });
    });
});
