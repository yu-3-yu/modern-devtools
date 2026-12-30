#!/usr/bin/env python3
"""catalog.json の repo からGitHub指標を取得し data/metrics.json に保存する。
使い方: GITHUB_TOKEN=xxx python scripts/fetch_metrics.py  (LIMIT=N で先頭N件だけ試せる)"""
import concurrent.futures as cf, datetime, json, os, pathlib, re, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "metrics.json"
# 本体の版だけを拾う(Helmチャートや部品パッケージのタグを除く)
VER = re.compile(r"^(?:v|r|release[-/]v?|version/|rel/v?|jenkins-|mimir-|n8n@|appium@|flowise@|flyway-|mysql-|mariadb-|selenium-|REL_|kestra-)?(\d+(?:[._]\d+){1,3})(?:\+k3s\d+|-stable|-lts|\.v\d+)?$")

def get(path):
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "devtools-catalog"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise

def key(tag):
    return tuple(int(x) for x in re.split(r"[._]", VER.match(tag)[1]))

def fetch(tool):
    repo = tool["repo"]
    try:
        r = get(f"/repos/{repo}")
        if not r:
            return tool["id"], None, "404 " + repo
        tag = date = None
        latest = get(f"/repos/{repo}/releases/latest")
        cands = [latest] if latest else []
        if not (latest and VER.match(latest["tag_name"])):
            cands = [x for x in (get(f"/repos/{repo}/releases?per_page=100") or []) if not x["prerelease"] and not x["draft"]]
        cands = [x for x in cands if VER.match(x["tag_name"])]
        if cands:
            best = max(cands, key=lambda x: key(x["tag_name"]))
            tag, date = best["tag_name"], best["published_at"][:10]
        else:
            tags = [x["name"] for x in (get(f"/repos/{repo}/tags?per_page=100") or []) if VER.match(x["name"])]
            tag = max(tags, key=key) if tags else None
        return tool["id"], {"stars": r["stargazers_count"], "pushed": r["pushed_at"][:10],
                            "archived": r["archived"], "release": tag, "release_date": date}, None
    except Exception as e:
        return tool["id"], None, f"{repo}: {e}"

def main():
    tools = [t for t in json.loads((ROOT / "data/catalog.json").read_text("utf-8"))["tools"] if t["repo"]]
    tools = tools[:int(os.environ.get("LIMIT", len(tools)))]
    try:
        out = json.loads(OUT.read_text("utf-8"))["tools"]
    except (OSError, ValueError, KeyError):
        out = {}
    ids = {t["id"] for t in tools}
    if "LIMIT" not in os.environ:   # 掲載をやめたツールの値を残さない
        out = {k: v for k, v in out.items() if k in ids}
    errors = []
    with cf.ThreadPoolExecutor(6) as ex:
        for id_, data, err in ex.map(fetch, tools):
            if err:
                errors.append(err)
            else:
                out[id_] = data
    OUT.write_text(json.dumps({"generated": datetime.date.today().isoformat(), "tools": out},
                              ensure_ascii=False, indent=0) + "\n", "utf-8")
    print(f"{len(tools) - len(errors)}/{len(tools)} ok")
    for e in errors:
        print("::warning::" + e)
    if len(errors) > len(tools) // 4:
        raise SystemExit("too many errors")

if __name__ == "__main__":
    main()
