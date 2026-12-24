// Faces of the slabs: node textures.mjs   (pain = Dock Ink, answer = Dock Green; the text sits in the strip that stays visible)
import { createRequire } from "node:module"; import fs from "node:fs"; import path from "node:path"; import { execSync } from "node:child_process";
const require = createRequire(import.meta.url), root = path.resolve("..");
let pw; try { pw = require("playwright"); } catch { pw = require(execSync("npm root -g").toString().trim() + "/playwright"); }
const src = fs.readFileSync(root + "/remotion/src/onefold2/logo.ts", "utf8"), g = (k) => src.match(new RegExp(`\\b${k}: "([^"]+)"`))[1];
const logo = (word, mark) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${mark ? "96" : "441.1"} 100" style="display:block;width:100%"><defs><linearGradient id="g" x1="2" y1="100" x2="88" y2="6" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#0A2C26"/><stop offset=".30" stop-color="#123E36"/><stop offset=".62" stop-color="#14806A"/><stop offset=".84" stop-color="#189C7E"/><stop offset="1" stop-color="#0C7261"/></linearGradient><linearGradient id="r" x1="6" y1="95" x2="76" y2="54" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#D2FBE8"/><stop offset=".28" stop-color="#96EFCC"/><stop offset=".56" stop-color="#4AD7AC"/><stop offset=".82" stop-color="#2CC99C" stop-opacity=".45"/><stop offset="1" stop-color="#2CC99C" stop-opacity="0"/></linearGradient><clipPath id="c"><path d="${g("d")}" clip-rule="evenodd"/></clipPath></defs><path d="${g("d")}" fill="url(#g)" fill-rule="evenodd"/><path d="${g("mass")}" fill="url(#r)" clip-path="url(#c)"/>${mark ? "" : `<g transform="translate(122,72)"><path d="${g("word")}" fill="${word}"/></g>`}</svg>`;
const B = JSON.parse(fs.readFileSync("blocks.json", "utf8"));
const font = `@font-face{font-family:M;src:url(data:font/ttf;base64,${fs.readFileSync("assets/Manrope-800.ttf").toString("base64")})}*{margin:0;box-sizing:border-box}`;
const b = await pw.chromium.launch();
const shot = async (w, h, html, file) => { const p = await b.newPage({ viewport: { width: w, height: h } }); await p.setContent(`<style>${font}body{width:${w}px;height:${h}px;position:relative;overflow:hidden;font-family:M;letter-spacing:-.03em}</style>${html}`); await p.evaluate(() => document.fonts.ready); await p.screenshot({ path: "assets/" + file }); await p.close(); };
for (const [i, k] of B.entries()) {
  const W = 1600, px = W / k.w, H = Math.round(k.h * px), top = k.ty * px;
  const line = (t, bg, fg) => `<div style="position:absolute;inset:0;background:${bg}"></div><div id=t style="position:absolute;left:0;right:0;top:${top}px;transform:translateY(-50%);text-align:center;white-space:nowrap;color:${fg};font-size:${k.fs * px}px;line-height:1">${t}</div>`;
  await shot(W, H, line(k.pain, "#101317", "#F5F7F8"), `pain${i}.png`);
  await shot(W, H, i < B.length - 1 ? line(k.answer, "#0F5F4A", "#fff") : `<div style="position:absolute;inset:0;background:#fff"></div><div style="position:absolute;left:22%;width:56%;top:${top}px;transform:translateY(-50%)">${logo("#0B0D10")}</div>`, `answer${i}.png`);
}
await shot(1200, 1200, `<div style="position:absolute;inset:0;background:#0F5F4A"></div><div style="position:absolute;left:400px;width:400px;top:90px;background:#fff;border-radius:50px;padding:62px 78px">${logo("", true)}</div><div style="position:absolute;left:0;right:0;top:510px;text-align:center;color:#fff;font-size:180px">Dockentra</div>`, "slab.png");
await shot(1200, 300, `<div style="position:absolute;inset:0;background:#F5F7F8"></div><div style="position:absolute;left:0;right:0;top:50px;text-align:center;color:#0B0D10;font-size:180px;line-height:1">Your shop</div>`, "sign.png");
await b.close();
