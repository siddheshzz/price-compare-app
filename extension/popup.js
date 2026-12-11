let current = null;
const out = document.getElementById("out");
const sendBtn = document.getElementById("send");
const result = document.getElementById("result");

document.getElementById("extract").addEventListener("click", async () => {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab?.id) { result.textContent = "No active tab."; return; }
  try {
    current = await chrome.tabs.sendMessage(tab.id, { type: "EXTRACT" });
  } catch (e) {
    result.textContent = "No extractor on this page (open an Amazon.in/Flipkart product page, then reload it).";
    return;
  }
  if (!current?.title) { result.textContent = "No product title found on this page."; return; }
  out.textContent = JSON.stringify(current, null, 1);
  sendBtn.disabled = false;
});

sendBtn.addEventListener("click", async () => {
  if (!current) return;
  try {
    const r = await fetch("http://localhost:8000/readings", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(current),
    });
    const body = await r.json();
    result.textContent = r.ok
      ? `Saved: status=${body.status} price=${body.price}`
      : `Backend rejected (${r.status}): ${JSON.stringify(body)}`;
  } catch (e) {
    result.textContent = "Could not reach backend at http://localhost:8000 — is it running?";
  }
});
