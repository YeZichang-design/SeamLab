// RGBA 输入已铺白。复制边界仅用于求梯度，路径不绕回。
export function energy({ data, width: w, height: h }) {
  const e = new Int32Array(w * h);
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      for (let c = 0; c < 3; c++) {
        const p = 4 * i + c;
        e[i] +=
          Math.abs(data[p + (x < w - 1 ? 4 : 0)] - data[p - (x ? 4 : 0)]) +
          Math.abs(
            data[p + (y < h - 1 ? 4 * w : 0)] - data[p - (y ? 4 * w : 0)],
          );
      }
    }
  return e;
}

// 按列号升序扫描并保留首次最小值。640 行的代价上界为 979200。
function minCol(a, start, lo, hi) {
  let j = lo;
  for (let x = lo + 1; x <= hi; x++) if (a[start + x] < a[start + j]) j = x;
  return j;
}
export function solve(e, w, method) {
  const h = e.length / w,
    cols = new Int32Array(h);
  if (method === "greedy") {
    let cost = 0;
    for (let y = 0; y < h; y++) {
      const x = cols[y - 1];
      cols[y] = minCol(
        e,
        y * w,
        y ? Math.max(0, x - 1) : 0,
        y ? Math.min(w - 1, x + 1) : w - 1,
      );
      cost += e[y * w + cols[y]];
    }
    return { cols, cost };
  }
  const table = Int32Array.from(e),
    parent = new Int32Array(e.length);
  for (let y = 1; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = y * w + x;
      parent[i] = minCol(
        table,
        i - w - x,
        Math.max(0, x - 1),
        Math.min(w - 1, x + 1),
      );
      table[i] += table[(y - 1) * w + parent[i]];
    }
  cols[h - 1] = minCol(table, (h - 1) * w, 0, w - 1);
  for (let y = h - 1; y > 0; y--) cols[y - 1] = parent[y * w + cols[y]];
  return { cols, cost: table[(h - 1) * w + cols[h - 1]], table, parent };
}
export function remove(img, cols) {
  const { width: w, height: h, data } = img,
    next = new ImageData(w - 1, h);
  for (let y = 0; y < h; y++) {
    const p = y * w * 4,
      q = p - y * 4,
      n = cols[y] * 4;
    next.data.set(data.subarray(p, p + n), q);
    next.data.set(data.subarray(p + n + 4, p + w * 4), q + n);
  }
  return next;
}
