const input = document.getElementById("tuneId");
const statusText = document.getElementById("status");
const results = document.getElementById("results");

input.addEventListener("keydown", async (event) => {
    if (event.key !== "Enter" || input.value === "") return;

    results.replaceChildren();
    statusText.textContent = "loading...";

    const response = await fetch(`/recommend/${encodeURIComponent(input.value)}`);
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        statusText.textContent = error.detail ?? `error ${response.status}`;
        return;
    }

    const data = await response.json();
    statusText.textContent = `after ${data.name}:`;

    for (const tune of data.recommendations) {
        const link = document.createElement("a");
        link.href = `https://thesession.org/tunes/${tune.tuneId}`;
        link.target = "_blank";
        link.textContent = tune.name;

        const item = document.createElement("li");
        item.append(link);
        results.append(item);
    }
});
