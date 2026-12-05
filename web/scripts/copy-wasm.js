// Copies the QR decoder's WebAssembly file into public/ so the browser can load it (run before build/dev).
const fs = require("fs");
const path = require("path");
const src = path.join(__dirname, "..", "node_modules", "zxing-wasm", "dist", "reader", "zxing_reader.wasm");
const dest = path.join(__dirname, "..", "public", "zxing_reader.wasm");
if (!fs.existsSync(src)) {
  console.error("zxing-wasm is not installed. Run: npm install");
  process.exit(1);
}
fs.mkdirSync(path.dirname(dest), { recursive: true });
fs.copyFileSync(src, dest);
console.log("Copied zxing_reader.wasm to public/");
