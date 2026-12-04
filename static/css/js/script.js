// CampusPulse JavaScript

document.addEventListener("DOMContentLoaded", () => {
    console.log("CampusPulse JavaScript connected successfully!");

    // Smooth scrolling for internal links
    document.querySelectorAll('a[href^="#"]').forEach(link => {
        link.addEventListener("click", function (event) {
            const target = document.querySelector(this.getAttribute("href"));

            if (target) {
                event.preventDefault();
                target.scrollIntoView({
                    behavior: "smooth"
                });
            }
        });
    });

    // Confirm before updating complaint status
    document.querySelectorAll(".update-form").forEach(form => {
        form.addEventListener("submit", event => {
            const confirmed = confirm("Are you sure you want to update this complaint?");
            if (!confirmed) {
                event.preventDefault();
            }
        });
    });
});