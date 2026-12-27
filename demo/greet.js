// The button's round trip: page -> preload -> Blood -> back. `window.vanadium` is all the
// page has; see preload.js.
document.getElementById("greet").addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = document.getElementById("name").value;
  const out = document.getElementById("greeting");
  window.vanadium.log(`greeting asked for by ${name}`);
  try {
    out.textContent = await window.vanadium.greet(name);
  } catch (error) {
    out.textContent = error.message;
  }
});
