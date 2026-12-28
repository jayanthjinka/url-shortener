const form = document.getElementById("shorten-form");

form.addEventListener("submit", function (event) {
    event.preventDefault();

    const urlInput = document.getElementById("url-input");
    const url = urlInput.value;

    fetch("/shorten", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ url: url })
    })
        .then(response => {
            if (!response.ok) {
                throw new Error("Failed to shorten URL");
            }

            return response.json();
        })
        .then(data => {
            const result = document.getElementById("result");
            result.textContent = data.short_url;
        })
        .catch(error => {
            const result = document.getElementById("result");
            result.textContent = error.message;
        });
});
