document.addEventListener("DOMContentLoaded", function () {
    const btn = document.getElementById("train-btn");
    const loading = document.getElementById("loading");
    const toastEl = document.getElementById("trainToast");
    const toastBody = document.getElementById("trainToastBody");
    const toast = new bootstrap.Toast(toastEl, { delay: 50000 }); // auto-hide after 5s

    btn.addEventListener("click", function (e) {
        e.preventDefault();

        // Show spinner and disable button
        btn.disabled = true;
        loading.style.display = "block";

        fetch("/train", { method: "POST" })
            .then(async res => {
                const data = await res.json();

                // Hide spinner and re-enable button
                loading.style.display = "none";
                btn.disabled = false;

                // Determine message
                const message = data.message || data.error || "Unknown response";

                // Set toast message
                toastBody.textContent = message;

                // Change toast color depending on success or failure
                toastEl.classList.remove("text-bg-success", "text-bg-danger");
                if (res.ok && data.success) {
                    toastEl.classList.add("text-bg-success");
                } else {
                    toastEl.classList.add("text-bg-danger");
                }

                // Show toast
                toast.show();
            })
            .catch(err => {
                loading.style.display = "none";
                btn.disabled = false;

                toastBody.textContent = "Training request failed!";
                toastEl.classList.remove("text-bg-success");
                toastEl.classList.add("text-bg-danger");
                toast.show();

                console.error("Training request error:", err);
            });
    });
});