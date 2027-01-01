import { energy, solve, remove } from "./core.js";
const $ = (id) => document.getElementById(id);
let original,
  current,
  candidate,
  history = [],
  index,
  version = 0,
  busy = false,
  tab = "studio";
const target = () => Number($("width").value);
const method = () => $("method").value;
const frame = () => new Promise((done) => requestAnimationFrame(done));

function draw(canvas, img, path) {
  canvas.width = img.width;
  canvas.height = img.height;
  const ctx = canvas.getContext("2d");
  ctx.putImageData(img, 0, 0);
  if (path) {
    ctx.fillStyle = "#00ffcd";
    path.forEach((x, y) => ctx.fillRect(x, y, 1, 1));
  }
}
function download(img, name) {
  const canvas = document.createElement("canvas");
  draw(canvas, img);
  const a = document.createElement("a");
  a.href = canvas.toDataURL();
  a.download = name + ".png";
  a.click();
}
const palette = [
  [16, 15, 40],
  [101, 51, 149],
  [231, 77, 74],
  [255, 248, 171],
];
function heatmap(e, w) {
  const out = new ImageData(w, e.length / w);
  e.forEach((v, i) => {
    const f = Math.sqrt(v / 1530) * (palette.length - 1),
      j = Math.min(palette.length - 2, Math.floor(f));
    for (let c = 0; c < 3; c++)
      out.data[4 * i + c] =
        palette[j][c] + (f - j) * (palette[j + 1][c] - palette[j][c]);
    out.data[4 * i + 3] = 255;
  });
  return out;
}
function lock() {
  const done =
    !current || current.width <= target() || !$("width").checkValidity();
  $("step").disabled = $("run").disabled =
    busy || done || history.length !== +$("time").value;
  $("time").disabled = busy || !history.length;
  $("save").disabled = busy || !current;
}
function show() {
  const e = energy(current),
    w = current.width;
  candidate = w > target() ? solve(e, w, method()) : null;
  const path = $("overlay").checked && candidate?.cols;
  draw($("picture"), current, path);
  draw($("heat"), heatmap(e, w), path);
  const n = +$("time").value;
  $("status").textContent =
    w +
    " × " +
    current.height +
    "　已删 " +
    n +
    " / " +
    (original.width - target()) +
    "　" +
    (candidate ? "候选代价 " + candidate.cost : "完成");
  const marked = new ImageData(
    original.data.slice(),
    original.width,
    original.height,
  );
  for (let i = 0; i < n; i++)
    history[i].forEach((p) => marked.data.set([255, 52, 93, 255], 4 * p));
  draw($("removed"), marked);
  lock();
}
function replay() {
  const n = +$("time").value,
    w = original.width - n;
  const deleted = new Uint8Array(original.width * original.height);
  for (let i = 0; i < n; i++) history[i].forEach((p) => (deleted[p] = 1));
  current = new ImageData(w, original.height);
  let q = 0;
  deleted.forEach((gone, p) => {
    if (!gone)
      current.data.set(original.data.subarray(4 * p, 4 * p + 4), 4 * q++);
  });
  show();
}
function step() {
  const { width: w, height: h } = current,
    cols = candidate.cols;
  // 左移后仍按原图行跨度访问索引，只有前 w-1 列有效。
  const removed = new Int32Array(h);
  cols.forEach((x, y) => {
    const start = y * original.width;
    removed[y] = index[start + x];
    index.copyWithin(start + x, start + x + 1, start + w);
  });
  history.push(removed);
  current = remove(current, cols);
  $("time").max = history.length;
  $("time").value = history.length;
}
async function run(all) {
  if (busy || !candidate || $("step").disabled) return;
  const token = version;
  busy = true;
  lock();
  do {
    step();
    show();
    if (!all) break;
    await frame();
    if (token !== version) return;
  } while (candidate);
  busy = false;
  lock();
}
function reset() {
  if (!original) return;
  version++;
  busy = false;
  history = [];
  index = Int32Array.from(
    { length: original.width * original.height },
    (_, i) => i,
  );
  current = original;
  $("time").max = $("time").value = 0;
  show();
  if (tab === "compare") compare();
}
function baseline(crop) {
  const w = target(),
    h = original.height;
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (crop)
    ctx.drawImage($("original"), -Math.floor((original.width - w) / 2), 0);
  else {
    ctx.imageSmoothingQuality = "low";
    ctx.drawImage($("original"), 0, 0, w, h);
  }
  return ctx.getImageData(0, 0, w, h);
}
async function compare() {
  const token = ++version;
  $("outputs").replaceChildren();
  if (!original || !$("width").checkValidity()) return;
  for (const [m, label] of Object.entries({
    linear: "浏览器平滑缩放",
    crop: "中心裁剪",
    greedy: "贪心",
    dp: "动态规划",
  })) {
    const card = document.createElement("article");
    $("outputs").append(card);
    card.textContent = label + " · 计算中…";
    let img = original,
      ms = 0;
    if (m === "linear" || m === "crop") {
      const t = performance.now();
      img = baseline(m === "crop");
      ms = performance.now() - t;
    } else {
      while (img.width > target()) {
        const t = performance.now();
        img = remove(img, solve(energy(img), img.width, m).cols);
        ms += performance.now() - t;
        if ((original.width - img.width) % 8 === 0) {
          await frame();
          if (version !== token) return;
        }
      }
    }
    const canvas = document.createElement("canvas"),
      btn = document.createElement("button");
    draw(canvas, img);
    card.textContent =
      label +
      " · " +
      img.width +
      " × " +
      img.height +
      " · " +
      ms.toFixed(1) +
      " ms";
    btn.textContent = "下载 " + label;
    btn.onclick = () => download(img, m);
    card.append(canvas, btn);
  }
}
let loading = 0;
async function load(file) {
  const id = ++loading;
  $("error").textContent = "";
  version++;
  busy = false;
  original = current = null;
  candidate = null;
  $("studio").hidden = $("compare").hidden = true;
  $("outputs").replaceChildren();
  $("source").textContent = "读取图片中…";
  lock();
  try {
    if (
      file &&
      (file.size > 10 * 1024 * 1024 ||
        !["image/jpeg", "image/png"].includes(file.type))
    )
      throw Error("请选择 10 MB 以内的 PNG 或 JPEG。");
    const name = $("sample").value;
    const blob =
      file ||
      (await (
        await fetch(name === "campus" ? "campus.png" : name + ".png")
      ).blob());
    const image = await createImageBitmap(blob, {
      colorSpaceConversion: "none",
    });
    if (id !== loading) {
      image.close();
      return;
    }
    const size = Math.min(1, 640 / Math.max(image.width, image.height));
    const canvas = $("original");
    canvas.width = Math.max(1, Math.round(image.width * size));
    canvas.height = Math.max(1, Math.round(image.height * size));
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(image, 0, 0, canvas.width, canvas.height);
    image.close();
    original = ctx.getImageData(0, 0, canvas.width, canvas.height);
    $("source").textContent =
      (file ? file.name : "内置样图") +
      "　·　工作图 " +
      canvas.width +
      " × " +
      canvas.height +
      "　·　青线为候选缝，下载不含标记";
    $("range").max = $("width").max = canvas.width;
    $("width").value = $("range").value = Math.max(
      1,
      Math.round(canvas.width * 0.8),
    );
    $("studio").hidden = tab !== "studio";
    $("compare").hidden = tab !== "compare";
    reset();
  } catch (err) {
    if (id !== loading) return;
    $("source").textContent = "未载入图片";
    $("error").textContent =
      err.name === "Error" ? err.message : "图片无法解码，请重新选图。";
  }
}
$("file").onchange = () => {
  const file = $("file").files[0];
  if (file) {
    $("sample").value = "";
    load(file);
  }
};
$("sample").onchange = () => {
  $("file").value = "";
  load();
};
$("width").required = true;
$("width").oninput = () => {
  if (!$("width").checkValidity()) {
    version++;
    busy = false;
    lock();
    $("outputs").replaceChildren();
    $("studio").hidden = true;
    $("error").textContent = "请输入 1 到工作图宽度之间的整数。";
    return;
  }
  $("error").textContent = "";
  $("studio").hidden = tab !== "studio" || !original;
  $("range").value = target();
  reset();
};
$("range").oninput = () => {
  $("width").value = $("range").value;
  $("width").oninput();
};
$("method").onchange = $("reset").onclick = reset;
$("overlay").onchange = () => {
  if (current) show();
};
$("time").oninput = replay;
$("step").onclick = () => run(false);
$("run").onclick = () => run(true);
$("save").onclick = () => download(current, "seamlab");
for (const btn of document.querySelectorAll("nav button"))
  btn.onclick = () => {
    tab = btn.dataset.tab;
    version++;
    busy = false;
    for (const b of document.querySelectorAll("nav button"))
      b.classList.toggle("active", btn === b);
    for (const name of ["studio", "compare", "lab"])
      $(name).hidden = tab !== name || (name !== "lab" && !original);
    $("controls").hidden = $("error").hidden = tab === "lab";
    for (const name of ["step", "method", "run", "reset"])
      $(name).hidden = tab === "compare";
    if (tab === "compare") compare();
    if (tab === "studio" && original) {
      if ($("width").checkValidity()) show();
      else $("width").oninput();
    }
  };
function lab() {
  const inputs = [...$("matrix").children];
  $("table").replaceChildren();
  $("explain").textContent = "";
  if (inputs.some((i) => !i.checkValidity())) {
    $("costs").textContent = "每格请输入 0 至 9999 的整数。";
    return;
  }
  const e = inputs.map((i) => +i.value),
    d = solve(e, 3, "dp"),
    g = solve(e, 3, "greedy");
  $("costs").textContent =
    "DP " +
    d.cost +
    "　路径 " +
    d.cols.join(" → ") +
    "　｜　贪心 " +
    g.cost +
    "　路径 " +
    g.cols.join(" → ");
  d.table.forEach((v, i) => {
    const b = document.createElement("button"),
      x = i % 3,
      y = Math.floor(i / 3);
    b.textContent = v;
    if (d.cols[y] === x) b.classList.add("path");
    if (g.cols[y] === x) b.classList.add("local");
    b.onclick = () =>
      ($("explain").textContent = y
        ? "选上行第 " +
          d.parent[i] +
          " 列，" +
          (v - e[i]) +
          " + " +
          e[i] +
          " = " +
          v
        : "首行直接取能量 " + v);
    $("table").append(b);
  });
}
$("restore").onclick = () => {
  $("matrix").replaceChildren();
  [1, 2, 4, 1, 9, 1, 9, 9, 1].forEach((v, i) => {
    const a = document.createElement("input");
    a.type = "number";
    a.required = true;
    a.min = 0;
    a.max = 9999;
    a.value = v;
    a.setAttribute("aria-label", "能量 " + Math.floor(i / 3) + "," + (i % 3));
    a.oninput = lab;
    $("matrix").append(a);
  });
  lab();
};
$("restore").click();
load();
