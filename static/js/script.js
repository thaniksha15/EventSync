
document.addEventListener("DOMContentLoaded", function () {
    console.log("EventSync dashboard loaded successfully!");

    const statCards = document.querySelectorAll(".stat-card");

    statCards.forEach(function (card) {
        card.addEventListener("mouseenter", function () {
            card.style.transition = "0.2s ease";
        });
    });
});
