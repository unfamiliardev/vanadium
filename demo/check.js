// Shows what the page can and cannot load.
const results = document.getElementById("results");
const show = (text) => results.append(Object.assign(document.createElement("li"), { textContent: text }));

(async () => {
  show(`origin: ${location.origin}, secure context: ${isSecureContext}`);
  show(`data.json: ${(await (await fetch("data.json")).json()).greeting}`);
  // Each of these tries to leave the served folder or open a device.
  for (const url of ["missing.txt", "..%2fvanadium.exe", "..%5cvanadium.exe", "C%3a/Windows/win.ini", "nul"]) {
    show(`${url}: ${(await fetch(url)).status}`);
  }
  const big = await (await fetch("big.bin")).arrayBuffer();
  const bytes = new Uint8Array(big);
  show(`big.bin: ${bytes.length} bytes, intact: ${bytes.every((b, i) => b === (i % 251))}`);
  // Many requests at once, to exercise the reference counting.
  const many = await Promise.all(Array.from({ length: 300 }, () => fetch("data.json").then((r) => r.text())));
  show(`300 parallel requests: ${new Set(many).size === 1 ? "all identical" : "DIFFERENT"}`);
})().catch((error) => show(`ERROR: ${error}`));
