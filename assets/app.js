"use strict";
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const AXES = ["定番度", "導入しやすさ", "汎用性", "拡張性", "将来性"];
const LIC = { oss: "OSS", mixed: "一部制限", source: "ソース公開型" };
const KIND = { docker: "コマンド1つで試せる", compose: "公式の構成で起動", k8s: "Kubernetesが必要", cli: "PCに導入して使う" };
const STATUS = { caution: "注意あり", avoid: "新規採用は非推奨" };
const QUICK = ["E2Eテスト", "社内Wiki", "ログ", "SSO", "S3互換", "脆弱性", "RAG"];
// 言い換え（キーは小文字）。ログは「ログイン」「カタログ」等に一致させない
const ALIAS = { "e2eテスト": ["e2e"], "e2e": ["e2e"], "社内wiki": ["wiki"], "ナレッジ": ["ナレッジ", "wiki"], "シングルサインオン": ["sso"], "ログイン": ["login"], "kubernetes": ["kubernetes", "k8s"], "k8s": ["kubernetes", "k8s"], "データベース": ["データベース", "db"], "生成ai": ["llm", "rag"], "データ基盤": ["データパイプライン", "分析db"] };
const state = { q: "", cat: "", lic: "", kind: "", ver: false, safe: false, sort: "score" };
let T = [], CAT = [], CMP = [], ST = [], M = {}, S = {}, byId = {}, byName = {}, picked = [], shown = 24;

const total = (t) => t.score.reduce((a, b) => a + b, 0);
const fmt = (n) => (n >= 10000 ? (n / 10000).toFixed(1) + "万" : n.toLocaleString("ja-JP"));
const day = (d) => (d ? d.replaceAll("-", "/") : "");
const ver = (v) => String(v || "").replace(/^(release[-/]|version\/|rel\/|jenkins-|mimir-|n8n@|appium@|flowise@|flyway-|mysql-|mariadb-|selenium-|REL_|kestra-)/, "").replace(/^[vr](?=\d)/, "").replace(/_/g, ".");
const verified = (t) => S[t.id]?.ok;
const status = (t) => (M[t.id]?.archived && t.status === "ok" ? "caution" : t.status);
const norm = (s) => s.normalize("NFKC").toLowerCase();

const tags = (t, all) => {
  const st = status(t);
  return `<div class="tags">${st !== "ok" ? `<span class="tag ${st}">${STATUS[st]}</span>` : ""}${verified(t) ? '<span class="tag ok">起動確認済み</span>' : ""}<span class="tag ${t.lic}">${LIC[t.lic]}</span>${all ? `<span class="tag">${KIND[t.kind]}</span>` : ""}</div>`;
};
const cmdBox = (code, label, extra = "", cls = "") => `<div class="cmd ${cls}"><div class="bar"><span>${label}</span><span>${extra}<button data-copy>コピー</button></span></div><pre tabindex="0">${esc(code)}</pre></div>`;

/* ---- 一覧 ---- */
function match(t, skip) {
  if (skip !== "cat" && state.cat && t.cat !== state.cat) return false;
  if (skip !== "lic" && state.lic && t.lic !== state.lic) return false;
  if (skip !== "kind" && state.kind && t.kind !== state.kind) return false;
  if (state.ver && !verified(t)) return false;
  if (state.safe && status(t) !== "ok") return false;
  return norm(state.q).split(/\s+/).every((w) => (ALIAS[w] || [w]).some((x) => t.text.includes(x)));
}
const SORT = {
  score: (a, b) => total(b) - total(a) || b.score[0] - a.score[0],
  easy: (a, b) => b.score[1] - a.score[1] || total(b) - total(a),
  future: (a, b) => b.score[4] - a.score[4] || total(b) - total(a),
  stars: (a, b) => (M[b.id]?.stars || 0) - (M[a.id]?.stars || 0),
  recent: (a, b) => (M[b.id]?.release_date || "").localeCompare(M[a.id]?.release_date || ""),
  name: (a, b) => a.name.localeCompare(b.name, "ja"),
};
function card(t) {
  const m = M[t.id], n = total(t);
  return `<article class="card"><div><span class="cat">${esc(t.cat)}</span><h3><button data-tool="${t.id}">${esc(t.name)}</button></h3></div>
  ${tags(t)}<p>${esc(t.desc)}</p><p class="use">${esc(t.use)}</p>
  <div class="score" title="評価点（25点満点）"><span><b>${n}</b> / 25</span><span class="meter"><i style="width:${n * 4}%"></i></span></div>
  ${m ? `<div class="gh"><span>スター ${fmt(m.stars)}</span>${m.release ? `<span>最新 ${esc(ver(m.release))}${m.release_date ? `（${day(m.release_date)}）` : ""}</span>` : ""}</div>` : ""}
  <div class="foot"><button class="link" data-tool="${t.id}">詳細と起動方法</button><label><input type="checkbox" data-pick="${t.id}" ${picked.includes(t.id) ? "checked" : ""}> 比較に追加</label></div></article>`;
}
function options(el, key, list, label) {
  $(el).innerHTML = ["", ...list].map((v) => {
    const n = T.filter((t) => match(t, key) && (!v || t[key] === v)).length;
    return `<button data-f="${key}" data-v="${esc(v)}" aria-pressed="${state[key] === v}">${esc(v ? label(v) : "すべて")}<span>${n}</span></button>`;
  }).join("");
}
function render() {
  options("f-cat", "cat", CAT, (v) => v);
  options("f-lic", "lic", Object.keys(LIC), (v) => LIC[v]);
  options("f-kind", "kind", Object.keys(KIND), (v) => KIND[v]);
  const list = T.filter((t) => match(t)).sort(SORT[state.sort]);
  $("count").textContent = list.length > shown ? `${list.length}件中 ${shown}件を表示` : `${list.length}件`;
  $("more").hidden = list.length <= shown;
  $("cards").innerHTML = list.slice(0, shown).map(card).join("") || '<p class="empty">条件に合うツールがありません。言葉を短くするか、条件を減らしてください。</p>';
  $("reset").hidden = !(state.q || state.cat || state.lic || state.kind || state.ver || state.safe);
  if ($("q").value !== state.q) $("q").value = state.q;
  $("sort").value = state.sort; $("f-ver").checked = state.ver; $("f-safe").checked = state.safe;
}
function saveUrl() {
  const p = new URLSearchParams();
  for (const [k, v] of Object.entries(state)) if (v && !(k === "sort" && v === "score")) p.set(k, v === true ? "1" : v);
  const s = p.toString();
  history.replaceState(null, "", location.pathname + (s ? "?" + s : "") + location.hash);
}
function update(o) { Object.assign(state, o); shown = 24; render(); saveUrl(); }

/* ---- 詳細 ---- */
let lastFocus = null;
function openDialog(html, hash) {
  if (!$("dlg").open) lastFocus = document.activeElement;
  $("dlg-body").innerHTML = html;
  $("dlg").classList.toggle("wide", !hash);
  if (!$("dlg").open) $("dlg").showModal();
  $("dlg").scrollTop = 0;
  if (hash) history.replaceState(null, "", location.pathname + location.search + hash);
}
const head = (title, sub) => `<div class="dh"><div><span class="cat">${esc(sub)}</span><h2 id="dlg-title">${esc(title)}</h2></div><button class="btn" data-close>閉じる</button></div>`;
function showTool(id) {
  const t = byId[id]; if (!t) return;
  const m = M[id], s = S[id], st = status(t), groups = CMP.filter((g) => g.rows.some((r) => r[0] === t.name));
  const name = t.cmd.match(/--name (\S+)/g)?.map((x) => x.slice(7)).join(" ");
  const local = t.cmd.includes("${PWD}");
  const alt = [...new Set(groups.flatMap((g) => g.rows.map((r) => r[0])))].filter((n) => n !== t.name && byName[n]);
  const rank = T.filter((x) => x.cat === t.cat && total(x) > total(t)).length + 1;
  openDialog(`${head(t.name, t.cat)}<div class="db"><p>${esc(t.desc)}</p>${tags(t, true)}
  ${t.note || m?.archived ? `<div class="alert ${st}"><b>${st === "ok" ? "使う前に" : STATUS[st]}</b>${m?.archived && t.status !== "avoid" ? "GitHubのリポジトリは更新が止まっています（アーカイブ）。開発終了か移転かを公式サイトで確認してください。" : ""}${esc(t.note)}</div>` : ""}
  <h3>こんなときに</h3><p>${esc(t.use)}</p><h3>選ぶときの目安</h3><p>${esc(t.why)}</p>
  <h3>起動方法</h3>${cmdBox(t.cmd, KIND[t.kind])}
  <dl class="after">${t.open ? `<dt>開くURL</dt><dd><a href="${esc(t.open)}" target="_blank" rel="noopener">${esc(t.open)}</a>（起動後）</dd>` : ""}${t.login ? `<dt>初期ログイン</dt><dd>${esc(t.login)}</dd>` : ""}${local ? "<dt>実行場所</dt><dd>対象のファイルを置いたフォルダで実行</dd>" : ""}${name ? `<dt>停止と削除</dt><dd><code>docker rm -f ${esc(name)}</code></dd>` : ""}${s?.ok ? `<dt>起動確認</dt><dd>${day(s.date)}（Linux環境）</dd>` : ""}</dl>
  <h3>評価 ${total(t)} / 25（カテゴリ内 ${rank}位）</h3><div class="bars">${AXES.map((a, i) => `<span>${a}</span><span class="meter"><i style="width:${t.score[i] * 20}%"></i></span><span>${t.score[i]}</span>`).join("")}</div>
  <h3>基本情報</h3><dl class="dl"><div><dt>ライセンス</dt><dd>${esc(t.license)}</dd></div>${m ? `<div><dt>GitHubスター</dt><dd>${fmt(m.stars)}</dd></div>${m.release ? `<div><dt>最新リリース</dt><dd>${esc(ver(m.release))}${m.release_date ? `<br>${day(m.release_date)}` : ""}</dd></div>` : ""}<div><dt>最終更新</dt><dd>${day(m.pushed)}</dd></div>` : ""}</dl>
  ${alt.length ? `<h3>比較候補</h3><p>${alt.map((n) => `<button class="link" data-tool="${byName[n].id}">${esc(n)}</button>`).join("　")}</p>` : ""}
  <div class="dlinks"><a class="btn primary" href="${esc(t.url)}" target="_blank" rel="noopener">公式ドキュメント</a>${t.repo ? `<a class="btn" href="https://github.com/${esc(t.repo)}" target="_blank" rel="noopener">GitHub</a>` : t.src ? `<a class="btn" href="${esc(t.src)}" target="_blank" rel="noopener">ソースコード</a>` : ""}</div></div>`, "#tool/" + id);
}
async function showStack(id) {
  const s = ST.find((x) => x.id === id); if (!s) return;
  const path = `stacks/${id}/compose.yaml`;
  let y; try { const r = await fetch(path); if (!r.ok) throw 0; y = await r.text(); } catch { y = "# 読み込めませんでした。ダウンロードをお試しください。"; }
  const ok = S["stack:" + id];
  openDialog(`${head(s.title, "構成例")}<div class="db"><p>${esc(s.goal)}</p>${ok?.ok ? `<div class="tags"><span class="tag ok">起動確認済み ${day(ok.date)}</span></div>` : ""}
  <h3>1. 空のフォルダに compose.yaml を保存</h3>${cmdBox(y.trimEnd(), "compose.yaml", `<a href="${path}" download="compose.yaml">ダウンロード</a>`, "yaml")}
  <h3>2. 起動</h3>${cmdBox("docker compose up -d", "ターミナル")}
  <h3>3. ブラウザで開く</h3><dl class="after">${s.urls.map(([n, u]) => `<dt>${esc(n)}</dt><dd><a href="${esc(u)}" target="_blank" rel="noopener">${esc(u)}</a></dd>`).join("")}</dl>
  <div class="alert caution"><b>業務で使う前に</b>パスワードの初期値を必ず変更してください。同じフォルダの .env ファイルで上書きできます。</div>
  <h3>含まれるツール</h3><p>${s.tools.map((i) => `<button class="link" data-tool="${i}">${esc(byId[i].name)}</button>`).join("　")}</p></div>`, "#stack/" + id);
}
function showPicked() {
  const L = picked.map((i) => byId[i]);
  const row = (h, f) => `<tr><th scope="row">${h}</th>${L.map((t) => `<td>${f(t)}</td>`).join("")}</tr>`;
  openDialog(`${head("選んだツールの比較", L.length + "件")}<div class="db"><div class="scroll"><table style="table-layout:fixed;min-width:${150 + L.length * 190}px"><thead><tr><th scope="col">項目</th>${L.map((t) => `<th scope="col">${esc(t.name)}</th>`).join("")}</tr></thead><tbody>
  ${row("概要", (t) => esc(t.desc))}${row("向いている場面", (t) => esc(t.use))}${row("評価", (t) => `<b>${total(t)}</b> / 25`)}${AXES.map((a, i) => row(a, (t) => t.score[i])).join("")}${row("ライセンス", (t) => `${esc(t.license)}（${LIC[t.lic]}）`)}${row("試し方", (t) => KIND[t.kind])}${row("GitHubスター", (t) => (M[t.id] ? fmt(M[t.id].stars) : "―"))}${row("最新リリース", (t) => (M[t.id]?.release ? `${esc(ver(M[t.id].release))}<br>${day(M[t.id].release_date)}` : "―"))}${row("注意点", (t) => esc(t.note) || "―")}
  </tbody></table></div></div>`);
}
function tray() {
  $("tray").hidden = !picked.length;
  $("tray-names").textContent = picked.map((i) => byId[i].name).join("、") + (picked.length < 2 ? "（もう1つ以上選んでください。最大4つ）" : "");
  $("tray-open").disabled = picked.length < 2;
}

/* ---- 用途別比較 ---- */
// 「用途=ツール、用途=ツール。補足」を対応表にする
function pickHtml(p) {
  const [first, ...rest] = p.split("。"), parts = first.split("、").map((x) => x.split("="));
  if (!parts.every((x) => x.length === 2)) return esc(p);
  const note = rest.filter(Boolean).join("。");
  return `<dl>${parts.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v.replaceAll("+", " + "))}</dd>`).join("")}</dl>${note ? `<p>${esc(note)}。</p>` : ""}`;
}
function showCompare(i) {
  const g = CMP[i];
  $("cmp-select").value = i;
  $("cmp-list").querySelectorAll("button").forEach((b, k) => b.setAttribute("aria-current", k === i));
  $("cmp-body").innerHTML = `<h3 style="margin-top:0">${esc(g.title)}</h3><div class="pick"><b>選び方</b>${pickHtml(g.pick)}</div><div class="scroll"><table><thead><tr><th scope="col">ツール</th><th scope="col">特徴</th><th scope="col">向いている場面</th><th scope="col">注意点</th><th scope="col">ライセンス</th><th scope="col">評価</th></tr></thead><tbody>${g.rows.map((r) => {
    const t = byName[r[0]];
    return `<tr><th scope="row">${t ? `<button class="link" data-tool="${t.id}">${esc(r[0])}</button>` : esc(r[0])}</th><td>${esc(r[1])}</td><td>${esc(r[2])}</td><td>${esc(r[3])}</td><td>${t ? LIC[t.lic] : "―"}</td><td class="num">${t ? `<b>${total(t)}</b> / 25` : "―"}</td></tr>`;
  }).join("")}</tbody></table></div>`;
}

/* ---- イベント ---- */
function openHash() {
  const [, k, id] = decodeURIComponent(location.hash).match(/^#(tool|stack)\/([\w-]+)$/) || [];
  if (k === "tool") showTool(id); else if (k === "stack") showStack(id);
}
function bind() {
  document.addEventListener("click", async (e) => {
    const b = e.target.closest("button"); if (!b) { if (e.target === $("dlg")) $("dlg").close(); return; }
    const d = b.dataset;
    if (d.tool) showTool(d.tool);
    else if (d.stack) showStack(d.stack);
    else if (d.f) update({ [d.f]: d.v });
    else if ("close" in d) $("dlg").close();
    else if (d.cmp) showCompare(+d.cmp);
    else if (d.quick) { update({ q: d.quick, cat: "", lic: "", kind: "" }); $("catalog").scrollIntoView(); }
    else if ("copy" in d) {
      try { await navigator.clipboard.writeText(b.closest(".cmd").querySelector("pre").textContent); b.textContent = "コピーしました"; }
      catch { getSelection().selectAllChildren(b.closest(".cmd").querySelector("pre")); b.textContent = "選択しました（Ctrl+C）"; }
      setTimeout(() => (b.textContent = "コピー"), 1600);
    }
  });
  $("dlg").addEventListener("close", () => { if (/^#(tool|stack)\//.test(location.hash)) history.replaceState(null, "", location.pathname + location.search); lastFocus?.focus({ preventScroll: true }); });
  $("cards").addEventListener("change", (e) => {
    const id = e.target.dataset.pick; if (!id) return;
    if (e.target.checked && picked.length >= 4) { e.target.checked = false; $("tray-names").textContent = "比較できるのは4つまでです。先に解除してください。"; return; }
    picked = e.target.checked ? [...picked, id] : picked.filter((x) => x !== id); tray();
  });
  $("more").onclick = () => { const n = shown; shown += 24; render(); $("cards").children[n]?.querySelector("button").focus({ preventScroll: true }); };
  $("tray-open").onclick = showPicked;
  $("tray-clear").onclick = () => { picked = []; tray(); render(); };
  let timer; $("q").oninput = (e) => { clearTimeout(timer); timer = setTimeout(() => update({ q: e.target.value }), 120); };
  $("sort").onchange = (e) => update({ sort: e.target.value });
  $("f-ver").onchange = (e) => update({ ver: e.target.checked });
  $("f-safe").onchange = (e) => update({ safe: e.target.checked });
  $("reset").onclick = () => update({ q: "", cat: "", lic: "", kind: "", ver: false, safe: false });
  $("hero-search").onsubmit = (e) => { e.preventDefault(); update({ q: $("hq").value }); $("catalog").scrollIntoView(); };
  $("filter-toggle").onclick = (e) => e.target.setAttribute("aria-expanded", $("filters").classList.toggle("open"));
  $("cmp-select").onchange = (e) => showCompare(+e.target.value);
  addEventListener("hashchange", openHash);
  const links = [...document.querySelectorAll("nav a")];
  const io = new IntersectionObserver((es) => es.forEach((x) => { if (x.isIntersecting) links.forEach((a) => a.classList.toggle("on", a.hash === "#" + x.target.id)); }), { rootMargin: "-30% 0px -65%" });
  document.querySelectorAll("main>section").forEach((s) => io.observe(s));
}
const load = (f, fallback) => fetch("data/" + f, { cache: "no-cache" }).then((r) => { if (!r.ok) throw Error(f); return r.json(); }).catch((e) => { if (fallback === undefined) throw e; return fallback; });
(async () => {
  try {
    const [c, st, m, s] = await Promise.all([load("catalog.json"), load("stacks.json"), load("metrics.json", { tools: {} }), load("smoke.json", {})]);
    T = c.tools; CAT = c.categories; CMP = c.compare; ST = st; M = m.tools; S = s;
    for (const t of T) { byId[t.id] = byName[t.name] = t; t.text = norm([t.name, t.cat, t.desc, t.use, t.why, t.license, ...CMP.filter((g) => g.rows.some((r) => r[0] === t.name)).map((g) => g.title)].join(" ").replace(/ログイン|カタログ|ブログ|アナログ|ダイアログ/g, (x) => (x === "ログイン" ? "login" : ""))); }
    const p = new URLSearchParams(location.search);
    for (const k of ["q", "cat", "lic", "kind", "sort"]) if (p.get(k)) state[k] = p.get(k);
    state.ver = p.has("ver"); state.safe = p.has("safe");
    if (!SORT[state.sort]) state.sort = "score";
    const nv = T.filter(verified).length;
    $("figures").innerHTML = [["掲載ツール", T.length, "件"], ["起動確認済み", nv || "―", nv ? "件" : ""], ["用途別の比較", CMP.length, "分野"], ["構成例", ST.length, "種類"]].map(([a, b, u]) => `<div><dt>${a}</dt><dd>${b}<small>${u}</small></dd></div>`).join("");
    $("quick").innerHTML = QUICK.map((x) => `<button data-quick="${x}">${x}</button>`).join("");
    $("stack-list").innerHTML = ST.map((x) => `<article class="stack"><h3>${esc(x.title)}</h3><p>${esc(x.goal)}</p><p class="meta">${x.tools.map((i) => esc(byId[i].name)).join("、")}</p><div class="tags">${S["stack:" + x.id]?.ok ? '<span class="tag ok">起動確認済み</span>' : ""}<span class="tag">メモリの目安 ${esc(x.mem)}</span></div><button class="btn" data-stack="${x.id}">構成と手順を見る</button></article>`).join("");
    $("cmp-select").innerHTML = CMP.map((g, i) => `<option value="${i}">${esc(g.title)}</option>`).join("");
    $("cmp-list").innerHTML = CMP.map((g, i) => `<button data-cmp="${i}">${esc(g.title)}</button>`).join("");
    if (m.generated) $("m-date").textContent = `（取得日: ${day(m.generated)}）`;
    const sd = Object.values(S).map((x) => x.date).sort().pop(); if (sd) $("s-date").textContent = `（最終確認: ${day(sd)}）`;
    bind(); render(); showCompare(0); openHash();
  } catch (e) {
    console.error(e);
    $("cards").innerHTML = '<p class="empty">データを読み込めませんでした。ページを再読み込みしてください。</p>';
  }
})();
