#!/usr/bin/env python3
"""catalog.json の整合性、イメージ・リンクの実在を確認する。 --offline で整合性だけ確認。"""
import concurrent.futures as cf, json, pathlib, re, sys, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
cat = json.loads((ROOT / "data/catalog.json").read_text("utf-8"))
stacks = json.loads((ROOT / "data/stacks.json").read_text("utf-8"))
ACCEPT = ",".join(f"application/vnd.{x}+json" for x in (
    "oci.image.index.v1", "docker.distribution.manifest.list.v2", "docker.distribution.manifest.v2", "oci.image.manifest.v1"))
VALUED = {"-p", "-v", "-e", "-w", "-u", "--shm-size", "--name", "--ulimit", "--entrypoint", "--network", "--user", "--add-host"}

def req(url, headers=None, method="GET"):
    r = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (link-check)", **(headers or {})}, method=method)
    try:
        with urllib.request.urlopen(r, timeout=25) as x:
            return x.status, x.read(100000), x.headers
    except urllib.error.HTTPError as e:
        return e.code, b"", e.headers
    except Exception as e:
        return str(e)[:80], b"", {}

def image_of(line):
    toks = re.findall(r'(?:[^\s"\']|"[^"]*"|\'[^\']*\')+', line)[2:]
    while toks and toks[0].startswith("-"):
        toks = toks[2 if toks[0] in VALUED else 1:]
    return toks[0] if toks else None

def image_status(ref):
    name, tag = ref.rsplit(":", 1) if ":" in ref.split("/")[-1] else (ref, "latest")
    head, _, rest = name.partition("/")
    host, repo = (head, rest) if "." in head else ("registry-1.docker.io", name if rest else "library/" + name)
    url, h = f"https://{host}/v2/{repo}/manifests/{tag}", {"Accept": ACCEPT}
    st, _, hd = req(url, h, "HEAD")
    if st == 401:
        d = dict(re.findall(r'(\w+)="([^"]*)"', hd.get("WWW-Authenticate", "")))
        _, body, _ = req(f"{d.get('realm')}?service={d.get('service', '')}&scope=repository:{repo}:pull")
        try:
            j = json.loads(body)
        except ValueError:
            return st
        st, _, _ = req(url, {**h, "Authorization": "Bearer " + (j.get("token") or j.get("access_token"))}, "HEAD")
    return st

errs, warns = [], []
ids, names = [t["id"] for t in cat["tools"]], {t["name"] for t in cat["tools"]}
if len(set(ids)) != len(ids): errs.append("duplicate id")
for t in cat["tools"]:
    n = t["name"]
    if t["cat"] not in cat["categories"]: errs.append(f"{n}: unknown category")
    if len(t["score"]) != 5 or not all(1 <= x <= 5 for x in t["score"]): errs.append(f"{n}: score")
    for k in ("desc", "use", "why", "url", "cmd", "license"):
        if not t[k]: errs.append(f"{n}: empty {k}")
    if re.search(r"-p \d+:", t["cmd"]): errs.append(f"{n}: port is not bound to 127.0.0.1")
    if t["check"] != "skip" and re.search(r"<[^<>'\s]+>", t["cmd"]): errs.append(f"{n}: placeholder in tested command")
for s in stacks:
    errs += [f"stack {s['id']}: unknown tool {x}" for x in s["tools"] if x not in ids]
    if not (ROOT / "stacks" / s["id"] / "compose.yaml").exists(): errs.append(f"stack {s['id']}: no compose.yaml")

if "--offline" not in sys.argv:
    imgs = {}
    for t in cat["tools"]:
        for l in t["cmd"].split("\n"):
            if l.startswith("docker run"): imgs.setdefault(image_of(l), t["name"])
    for f in ROOT.glob("stacks/*/compose.yaml"):
        for m in re.findall(r"^\s+image: (\S+)", f.read_text("utf-8"), re.M): imgs.setdefault(m, f.parent.name)
    with cf.ThreadPoolExecutor(10) as ex:
        ri = list(zip(imgs.items(), ex.map(image_status, imgs)))
        ru = list(zip(cat["tools"], ex.map(lambda t: req(t["url"])[0], cat["tools"])))
    for (img, who), st in ri:
        if st == 404 or st == 401: errs.append(f"image {img} ({who}): {st}")
        elif st != 200: warns.append(f"image {img} ({who}): {st}")
    for t, st in ru:
        if st in (404, 410): errs.append(f"link {t['name']} {t['url']}: {st}")
        elif st != 200: warns.append(f"link {t['name']} {t['url']}: {st}")
    print(f"images {len(imgs)}, links {len(ru)}")
for w in warns: print("::warning::" + w)
for e in errs: print("::error::" + e)
print("NG" if errs else "OK")
sys.exit(bool(errs))
