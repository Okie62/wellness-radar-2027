// Usage: node shot.mjs <url> <out.png> <width> <mobile:0|1> [clickSelector] [evalAfter]
import { spawn } from "node:child_process";
import { writeFileSync } from "node:fs";
const [url, out, widthArg, mobileArg, click, after] = process.argv.slice(2);
const width = Number(widthArg || 1280), mobile = mobileArg === "1";
const port = 9500 + Math.floor(Math.random() * 400);
const chrome = spawn("google-chrome", ["--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", `--remote-debugging-port=${port}`, `--window-size=${width},1000`, "about:blank"], { stdio: "ignore" });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let targets;
for (let i = 0; i < 40; i++) { try { targets = await (await fetch(`http://127.0.0.1:${port}/json`)).json(); if (targets.length) break; } catch {} await sleep(250); }
const page = targets.find((t) => t.type === "page");
const ws = new WebSocket(page.webSocketDebuggerUrl);
await new Promise((r) => (ws.onopen = r));
let n = 0; const pending = new Map();
ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id && pending.has(m.id)) { pending.get(m.id)(m); pending.delete(m.id); } };
const send = (method, params = {}) => new Promise((r) => { const i = ++n; pending.set(i, r); ws.send(JSON.stringify({ id: i, method, params })); });
const ev = async (expression) => { const r = await send("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true }); if (r.result?.exceptionDetails) return "EXC " + JSON.stringify(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text); return r.result?.result?.value; };
await send("Emulation.setDeviceMetricsOverride", { width, height: mobile ? 844 : 1000, deviceScaleFactor: 1, mobile });
await send("Page.enable");
await send("Page.navigate", { url });
await sleep(3500);
if (click) { await ev(`document.querySelector(${JSON.stringify(click)}).click()`); await sleep(2500); }
if (after) { console.log("eval:", await ev(after)); await sleep(1500); }
await ev(`(async()=>{for(let y=0;y<document.body.scrollHeight;y+=500){scrollTo(0,y);await new Promise(r=>setTimeout(r,120));}scrollTo(0,0);})()`);
await sleep(2500);
const info = await ev(`JSON.stringify({url:location.href,roads:document.body.classList.contains('show-roads'),cards:[...document.querySelectorAll('#view-roads article.trip')].filter(e=>e.offsetParent).length,tripcards:[...document.querySelectorAll('#view-trips article.trip')].filter(e=>e.offsetParent).length,imgsBad:[...document.images].filter(i=>i.offsetParent&&(!i.complete||i.naturalWidth===0)).map(i=>i.getAttribute('src')),scrollW:document.documentElement.scrollWidth,vw:innerWidth,h1:[...document.querySelectorAll('h1')].filter(e=>e.offsetParent).map(e=>e.textContent),nav:[...document.querySelectorAll('nav a')].filter(e=>e.offsetParent).map(e=>e.textContent),mapTiles:document.querySelectorAll('.leaflet-tile-loaded').length})`);
console.log(info);
const m = await send("Page.getLayoutMetrics");
const h = Math.ceil(m.result.cssContentSize.height);
const shot = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true, clip: { x: 0, y: 0, width, height: h, scale: 1 } });
writeFileSync(out, Buffer.from(shot.result.data, "base64"));
ws.close(); chrome.kill();
