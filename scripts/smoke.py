#!/usr/bin/env python3
"""掲載コマンドと構成例を実際に起動して確認する(要Docker・Linux)。
使い方: python scripts/smoke.py tools 0/8   |   python scripts/smoke.py stack local-dev"""
import datetime, json, os, pathlib, re, shutil, socket, ssl, subprocess, sys, tempfile, time, urllib.error, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
WAIT = {"gitlab-ce": 420, "openproject": 300, "sonarqube": 240, "nexus-repository": 240, "apache-airflow": 240, "rundeck": 240, "appsmith": 240, "open-webui": 300}

def sh(cmd, timeout=600, cwd=None):
    try:
        p = subprocess.run(["bash", "-c", cmd], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=timeout, cwd=cwd)
        return p.returncode, (p.stdout + p.stderr)
    except subprocess.TimeoutExpired:
        return 124, "timeout"

def http(url, wait):
    """5xx以外の応答が返るまで待つ"""
    ctx = ssl._create_unverified_context()
    end, last = time.time() + wait, ""
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=10, context=ctx) as r:
                return True, f"HTTP {r.status}"
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code < 500 and e.code != 404:
                return True, last
        except Exception as e:
            last = type(e).__name__ + ": " + str(e)[:80]
        time.sleep(3)
    return False, last

def tail(txt, n=400):
    return re.sub(r"\s+", " ", re.sub(r"\x1b\[[0-9;]*m", "", txt)).strip()[-n:]

def running(name):
    return sh(f"docker inspect -f '{{{{.State.Running}}}} {{{{.RestartCount}}}}' {name}")[1].strip() == "true 0"

def check_tool(t):
    work = tempfile.mkdtemp()
    shutil.copytree(ROOT / "tests/fixtures", work, dirs_exist_ok=True)
    sh(f"chmod -R 777 {work}")
    cmd = "set -e\n" + t["cmd"].replace(" -it ", " -i ")
    code, out = sh(cmd, 900, work)
    ok, detail = code == 0, f"exit {code}"
    if t["check"] == "exit":
        ok = code in t.get("okexit", [0])
    elif ok:
        if t["check"] == "http":
            ok, detail = http(t["open"], WAIT.get(t["id"], 150))
        else:
            time.sleep(30)
            ok, detail = running(t["id"]), "running 30s"
            m = re.search(r"-p 127\.0\.0\.1:(\d+)", t["cmd"])
            if ok and m:
                try:
                    socket.create_connection(("127.0.0.1", int(m[1])), 5).close()
                except OSError as e:
                    ok, detail = False, str(e)
        if ok and not running(t["id"]):
            ok, detail = False, "container restarted or exited"
        if not ok:
            detail += " | " + tail(sh(f"docker logs --tail 15 {t['id']}")[1])
    if not ok and t["check"] == "exit" or code:
        detail += " | " + tail(out)
    sh("docker ps -aq | xargs -r docker rm -fv; docker volume prune -af; docker image prune -af")
    return ok, detail

def check_stack(s):
    d = ROOT / "stacks" / s["id"]
    code, out = sh("docker compose up -d --quiet-pull", 1200, d)
    if code:
        return False, tail(out)
    res = [(n, *http(u, 300)) for n, u in s["urls"]]
    ok = all(r[1] for r in res)
    detail = ", ".join(f"{n}: {x}" for n, _, x in res)
    time.sleep(10)
    bad = sh("docker compose ps -a --format '{{.Service}} {{.State}}' | grep -v running", cwd=d)[1].strip()
    if bad:
        ok, detail = False, detail + " | " + bad
    if not ok:
        detail += " | " + tail(sh("docker compose logs --tail 12", cwd=d)[1], 900)
    if ok and s["id"] == "monitoring":   # ログとメトリクスが実際に届いているか
        time.sleep(20)
        v = json.load(urllib.request.urlopen("http://localhost:9090/api/v1/query?query=sum(up)"))["data"]["result"]
        ok = bool(v) and float(v[0]["value"][1]) == 4
        detail += f" | up={v and v[0]['value'][1]}/4"
        _, o = sh("docker compose exec -T grafana wget -qO- http://loki:3100/loki/api/v1/labels || docker compose exec -T grafana curl -s http://loki:3100/loki/api/v1/labels", cwd=d)
        ok = ok and '"container"' in o
        detail += " | loki labels " + tail(o, 120)
    sh("docker compose down -v", cwd=d)
    return ok, detail

def main():
    mode, arg = sys.argv[1], sys.argv[2]
    today, res = datetime.date.today().isoformat(), {}
    if mode == "tools":
        i, n = map(int, arg.split("/"))
        tools = [t for t in json.loads((ROOT / "data/catalog.json").read_text("utf-8"))["tools"] if t["check"] != "skip"]
        only = set(filter(None, os.environ.get("ONLY", "").split(",")))
        tools = [t for t in tools if not only or t["id"] in only]
        for t in tools[i::n]:
            t0 = time.time()
            ok, detail = check_tool(t)
            res[t["id"]] = {"ok": ok, "date": today, "detail": "" if ok else detail[:700]}
            print("PASS" if ok else "FAIL", t["id"], f"{time.time() - t0:.0f}s", detail, flush=True)
    else:
        s = next(x for x in json.loads((ROOT / "data/stacks.json").read_text("utf-8")) if x["id"] == arg)
        ok, detail = check_stack(s)
        res["stack:" + arg] = {"ok": ok, "date": today, "detail": "" if ok else detail[:1500]}
        print("PASS" if ok else "FAIL", arg, detail)
    pathlib.Path(f"smoke-{mode}-{arg.replace('/', '-')}.json").write_text(json.dumps(res, ensure_ascii=False), "utf-8")

if __name__ == "__main__":
    main()
