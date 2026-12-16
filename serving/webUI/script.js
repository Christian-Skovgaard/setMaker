const input = document.getElementById("tuneId");
const statusText = document.getElementById("status");
const results = document.getElementById("results");

// The Session stores "Earl's Chair, The" so names sort by the main word
const displayName = (name) => name.replace(/^(.*), The$/i, "The $1");

// asks the API and fills the list; used by both the id box and the paste form
async function showRecommendations(url, options) {
    results.replaceChildren();
    statusText.textContent = "loading...";

    const response = await fetch(url, options);
    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        // our own errors are a string, FastAPI's validation errors are a list
        const detail = Array.isArray(error.detail) ? error.detail[0].msg : error.detail;
        statusText.textContent = detail ?? `error ${response.status}`;
        return;
    }

    // one clickable list item per suggestion, best first
    const data = await response.json();
    statusText.textContent = `after ${displayName(data.name)}:`;

    for (const tune of data.recommendations) {
        const link = document.createElement("a");
        link.href = `https://thesession.org/tunes/${tune.tuneId}`;
        link.target = "_blank";
        link.textContent = displayName(tune.name);

        const item = document.createElement("li");
        item.append(link);
        results.append(item);
    }
}

// Enter in the tune id box
input.addEventListener("keydown", (event) => {
    if (event.key !== "Enter" || input.value === "") return;
    showRecommendations(`/recommend/${encodeURIComponent(input.value)}`);
});

const form = document.getElementById("newTune");
const abc = document.getElementById("abc");
const field = (id) => document.getElementById(id);

// fill the dropdowns from R:, M: and K: lines, if the pasted ABC has them
abc.addEventListener("input", () => {
    const header = (letter) => abc.value.match(new RegExp(`^${letter}:[ \\t]*(.+)$`, "m"))?.[1].trim();
    const select = (id, value) => {
        const match = [...field(id).options].find((o) => o.value.toLowerCase() === value?.toLowerCase());
        if (match) field(id).value = match.value;
    };

    select("type", header("R"));
    const meter = header("M");
    select("meter", { C: "4/4", "C|": "4/4" }[meter] ?? meter);

    const key = header("K")?.match(/^([A-G][#b]?)\s*([A-Za-z]*)/);
    if (!key) return;
    const modes = { "": "major", maj: "major", m: "minor", min: "minor", aeo: "minor", ion: "major",
        dor: "dorian", mix: "mixolydian", lyd: "lydian", phr: "phrygian", loc: "locrian" };
    const short = key[2].toLowerCase();
    select("tonic", key[1]);
    select("mode", modes[short === "m" ? "m" : short.slice(0, 3)]);
});

// the recommend button under the ABC box
form.addEventListener("submit", (event) => {
    event.preventDefault(); // stops the browser from reloading the page

    const mode = field("tonic").value + field("mode").value; // like "Gmajor"
    const newTune = {
        abc: abc.value,
        type: field("type").value,
        meter: field("meter").value,
        mode: mode,
    };

    showRecommendations("/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newTune),
    });
});
