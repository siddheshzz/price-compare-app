// Extracts the *visible* product info from the open page. No fetching,
// no CAPTCHA/anti-bot interaction — only what the page already displays.
function parseInr(text) {
  if (!text) return null;
  const m = String(text).replace(/₹/g, "").match(/[\d,]+(\.\d+)?/);
  return m ? Math.round(parseFloat(m[0].replace(/,/g, ""))) : null;
}
function clean(s) { return (s || "").replace(/\s+/g, " ").trim(); }

function extract() {
  const host = location.hostname;
  if (host.includes("amazon")) {
    const priceEl = document.querySelector("#corePrice_feature_div .a-offscreen, .a-price .a-offscreen");
    const mrpEl = document.querySelector(".a-text-price .a-offscreen");
    const asin = location.pathname.match(/\/dp\/([A-Z0-9]{10})/);
    return {
      title: clean(document.querySelector("#productTitle")?.textContent),
      price: parseInr(priceEl?.textContent), mrp: parseInr(mrpEl?.textContent),
      in_stock: clean(document.querySelector("#availability")?.textContent).toLowerCase().includes("in stock"),
      seller: clean(document.querySelector("#sellerProfileTriggerId")?.textContent) || null,
      condition: "new", source: "browser", store: "Amazon.in",
      product_url: asin ? `https://www.amazon.in/dp/${asin[1]}` : location.href,
      external_product_id: asin ? asin[1] : null,
    };
  }
  if (host.includes("flipkart")) {
    let price = null, sku = null, inStock = null;
    try {
      const ld = JSON.parse(document.querySelector('script[type="application/ld+json"]')?.textContent || "[]");
      const item = (Array.isArray(ld) ? ld : [ld]).find((x) => x && x["@type"] === "Product");
      if (item) {
        price = item.offers?.price ?? null; sku = item.sku ?? null;
        inStock = String(item.offers?.availability || "").endsWith("InStock");
      }
    } catch (e) { /* fall through with nulls */ }
    const m = document.body?.innerText.match(/Seller\s*:\s*([^\n]+)/);
    return {
      title: clean(document.querySelector("h1")?.textContent),
      price: price != null ? Number(price) : null, mrp: null,
      in_stock: inStock, seller: m ? m[1].trim() : "Flipkart",
      condition: "new", source: "browser", store: "Flipkart",
      product_url: location.href.split("&lid=")[0],
      external_product_id: sku,
    };
  }
  return null;
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg && msg.type === "EXTRACT") sendResponse(extract());
  return true;
});
