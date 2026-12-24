// Captions + end card + sound: node finish.mjs [--stills]   chunks/*.mp4 + out/mix.wav -> out/dockentra-domino.mp4 (1080x1920, 24 fps)
import { createRequire } from "node:module"; import fs from "node:fs"; import path from "node:path"; import { execSync } from "node:child_process";
const require = createRequire(import.meta.url), root = path.resolve("..");
let pw; try { pw = require("playwright"); } catch { pw = require(execSync("npm root -g").toString().trim() + "/playwright"); }
const LOGO_Y = +(process.env.LOGO_Y ?? 298), BG = process.env.BG ?? "#f8faf2";        // logo centre and background in the last 3D frame
const CARD = 562, TOTAL = 645, tmp = "/tmp/claude-0/domino-over"; fs.rmSync(tmp, { recursive: true, force: true }); fs.mkdirSync(tmp, { recursive: true });
const src = fs.readFileSync("textures.mjs", "utf8"), ls = fs.readFileSync(root + "/remotion/src/onefold2/logo.ts", "utf8");
const g = (k) => ls.match(new RegExp(`\\b${k}: "([^"]+)"`))[1]; const logo = eval(src.match(/const logo = (.*);\n/)[1]);
const font = fs.readFileSync("assets/Manrope-800.ttf").toString("base64");
const cl = (x) => Math.min(1, Math.max(0, x)), out = (x) => 1 - (1 - cl(x)) ** 4, io = (x) => { x = cl(x); return x < .5 ? 4 * x ** 3 : 1 - (2 - 2 * x) ** 3 / 2; };
// the card stays a hair below opaque: a fully opaque PNG loses its alpha channel and ffmpeg would restart the graph there
const CAPS = [["It starts small.", 5, 34, 1530], ["That’s where<br>we come in.", 294, 342, 1580]];
const line = (t, y, size, col, o, dy) => `<div style="position:absolute;left:0;right:0;top:${y}px;transform:translateY(calc(-50% + ${dy.toFixed(2)}px));text-align:center;font-size:${size}px;line-height:1.12;color:${col};opacity:${o.toFixed(3)}">${t}</div>`;
const frame = (f) => {
  let h = "";
  for (const [t, a, b, y] of CAPS) if (f >= a && f <= b) h += line(t, y, 92, "#101317", Math.min(out((f - a) / 9), cl((b - f) / 6)), 36 * (1 - out((f - a) / 12)));
  if (f >= CARD) {
    const y = LOGO_Y + (730 - LOGO_Y) * io((f - 569) / 22);
    h += `<div style="position:absolute;inset:0;opacity:${Math.min(.995, cl((f - CARD) / 6))}"><div style="position:absolute;inset:0;background:${BG}"></div><div style="position:absolute;left:${(1080 - 800) / 2}px;width:800px;top:${y}px;transform:translateY(-50%)">${logo("#0B0D10")}</div>`
      + line("Tell us what’s<br>slowing you down.", 1040, 96, "#101317", out((f - 584) / 12), 40 * (1 - out((f - 584) / 14)))
      + line("dockentra.ie", 1270, 64, "#0F5F4A", out((f - 597) / 12), 30 * (1 - out((f - 597) / 14))) + "</div>";
  }
  return h;
};
const b = await pw.chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
await p.setContent(`<style>@font-face{font-family:M;src:url(data:font/ttf;base64,${font})}*{margin:0}body{font-family:M;letter-spacing:-.03em;background:transparent}</style><div id=r></div><span style="opacity:0">x</span>`);
await p.evaluate(() => document.fonts.load("20px M"));
let last = "", lastF = "";
for (let f = 0; f < TOTAL; f++) {
  const h = frame(f), file = `${tmp}/${String(f).padStart(4, "0")}.png`;
  if (h === last && lastF) { fs.copyFileSync(lastF, file); continue; }
  await p.evaluate((x) => { document.getElementById("r").innerHTML = x; }, h); await p.screenshot({ path: file, omitBackground: true }); last = h; lastF = file;
}
await b.close();
if (process.argv.includes("--overlay")) process.exit();
const list = fs.readdirSync("chunks").filter((x) => x.endsWith(".mp4")).sort(); fs.writeFileSync("/tmp/claude-0/domino-list.txt", list.map((x) => `file '${path.resolve("chunks", x)}'`).join("\n"));
execSync(`ffmpeg -loglevel error -y -f concat -safe 0 -i /tmp/claude-0/domino-list.txt -framerate 24 -i ${tmp}/%04d.png -i out/mix.wav -filter_complex "[0:v]scale=1080:1920:flags=lanczos,unsharp=5:5:0.5:5:5:0,fps=24,format=yuv444p,setsar=1[a];color=white:s=1080x1920:r=24:d=5,format=yuv444p,setsar=1[w];[a][w]concat=n=2:v=1:a=0[v];[v][1:v]overlay=shortest=1:format=auto,noise=alls=2:allf=t,format=yuv420p[o]" -map "[o]" -map 2:a -frames:v ${TOTAL} -r 24 -c:v libx264 -preset slow -crf 18 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart out/dockentra-domino.mp4`, { stdio: "inherit" });
console.log("out/dockentra-domino.mp4");
