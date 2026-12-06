"""每日维护：拉取公开数据 → 重建 docs/data.json → 有变化就提交并推送。
不调用任何大模型。建议用 cron 每天跑一次，例如：
  20 7 * * * cd ~/hog-cycle-value && /usr/bin/python3 tools/update.py >> ~/hog-cycle-value-update.log 2>&1
"""
import subprocess, sys, urllib.request, pathlib, datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import make_data  # noqa: E402

SOURCES = {
    # MaxQuant 猪周期研究台：每条观测都带农业农村部、统计局、发改委原表链接
    "mq_observations.csv": "https://maxquantlab.github.io/HogCycleResearch/observations.csv",
    "mq_weekly.csv": "https://maxquantlab.github.io/HogCycleResearch/weekly-observations.csv",
}


def fetch(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "hog-cycle-value-updater"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def main():
    now = datetime.datetime.now().isoformat(timespec="seconds")
    git("pull", "--rebase", "-q")
    for name, url in SOURCES.items():
        try:
            body = fetch(url)
            if len(body) > 1000:
                (ROOT / "data" / name).write_bytes(body)
                print(now, "ok", name, len(body))
        except Exception as e:  # 单个数据源失败不影响其余
            print(now, "fail", name, e)
    make_data.build()
    if not git("status", "--porcelain", "data", "docs").stdout.strip():
        print(now, "no change")
        return
    git("add", "data", "docs")
    git("commit", "-q", "-m", f"数据日更 {datetime.date.today().isoformat()}")
    r = git("push", "-q")
    print(now, "pushed" if r.returncode == 0 else "push failed: " + r.stderr.strip())


if __name__ == "__main__":
    main()
