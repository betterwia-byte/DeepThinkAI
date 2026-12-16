const URL = "https://script.google.com/macros/s/EXEMPLE/exec";
document.getElementById("nl").addEventListener("submit", e => { e.preventDefault(); fetch(URL, {method: "POST", body: new FormData(e.target)}); });
