"""Чистый проект: обнаружение скилла и два запуска вне каталога пакета."""
import hashlib
import json
import os
from pathlib import Path
from queue import Queue
import shutil
import subprocess
import sys
import tempfile
from threading import Thread

ROOT = Path(__file__).resolve().parents[1]
NAME = "spurv-cad-to-eskd"
ROUTE = [
    "plate", "solid", "rectangular_outline", "offset_counterbores",
    "stepped_cut", "through_hole", "blind_flat_hole",
]


def run_json(args, *, cwd, env):
    r = subprocess.run(args,cwd=cwd,env=env,capture_output=True,encoding="utf-8",timeout=90)
    assert r.returncode==0, r.stderr
    return json.loads(r.stdout)


def discover(codex, project, env):
    proc = subprocess.Popen([codex,"app-server","--stdio"],cwd=project,env=env,
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                            text=True,encoding="utf-8")
    messages=Queue()
    def receive():
        for line in proc.stdout:
            messages.put(line)
        messages.put("")
    Thread(target=receive,daemon=True).start()
    try:
        queries=[
            {"id":1,"method":"initialize","params":{"clientInfo":{"name":"skill-smoke","version":"1"}}},
            {"method":"initialized"},
            {"id":2,"method":"skills/list","params":{"cwds":[str(project)],"forceReload":True}},
        ]
        for q in queries:
            proc.stdin.write(json.dumps(q)+"\n")
        proc.stdin.flush()
        for _ in range(50):
            line=messages.get(timeout=15)
            assert line, "Codex App Server завершился до ответа skills/list"
            response=json.loads(line)
            if response.get("id")==2:
                return response["result"]["data"]
        raise AssertionError("Нет ответа skills/list")
    finally:
        if proc.poll() is None:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def snapshot(root):
    return {p.relative_to(root):hashlib.sha256(p.read_bytes()).digest()
            for p in root.rglob("*") if p.is_file()}


with tempfile.TemporaryDirectory() as work:
    work=Path(work).resolve()
    project=work/"Чистый проект"
    package=project/".agents"/"skills"/NAME
    package.mkdir(parents=True)
    env={k:os.environ[k] for k in ("PATH","SystemRoot","LANG","LC_ALL") if k in os.environ}
    home=work/"home"
    codex_home=home/"codex"
    codex_home.mkdir(parents=True)
    env.update(HOME=str(home),USERPROFILE=str(home),CODEX_HOME=str(codex_home),PYTHONDONTWRITEBYTECODE="1")
    subprocess.run(["git","init","-q",str(project)],check=True,env=env,timeout=10)
    for name in ("agents","references","scripts","examples","tests","assets"):
        shutil.copytree(ROOT/name,package/name,ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copyfile(ROOT/"SKILL.md",package/"SKILL.md")
    # Одноимённый скрипт вызывающего проекта не должен перехватывать маршрут.
    shadow=project/"scripts"
    shadow.mkdir()
    (shadow/"profile_preflight.py").write_text("raise SystemExit(99)\n",encoding="utf-8")
    before=snapshot(package)
    codex=shutil.which("codex")
    assert codex, "Нужен Codex CLI с методом app-server skills/list"
    entry,=discover(codex,project,env)
    skill,=(s for s in entry["skills"] if s["name"]==NAME)
    assert not entry["errors"] and skill["enabled"] and skill["scope"]=="repo"
    assert Path(skill["path"])==package/"SKILL.md"
    script_dir=Path(skill["path"]).parent/"scripts"
    preflight=run_json([sys.executable,str(script_dir/"profile_preflight.py"),*ROUTE],
                       cwd=project,env=env)
    # The previously fixed-reference example has since gained a guarded live
    # draft route. Preserve the stricter semantic checks, not the stale label.
    assert preflight["route"]=="draft" and preflight["profile_reference"]=="references/stepped-section.md"
    assert preflight["auto_draft_candidate"] is True and "prepare --profile stepped_section" in preflight["draft_entrypoint"]
    assert preflight["unhandled_features"]==[] and preflight["missing_required_features"]==[] and preflight["release_allowed"] is False
    blocked=run_json([sys.executable,str(script_dir/"profile_preflight.py"),*ROUTE,"unknown_feature"],cwd=project,env=env)
    assert blocked["route"]=="manual" and blocked["unhandled_features"]==["unknown_feature"]
    assert blocked["auto_draft_candidate"] is False and blocked["draft_entrypoint"] is None and blocked["release_allowed"] is False
    report=run_json([sys.executable,str(script_dir/"check_bundle.py")],cwd=project,env=env)
    assert report["package_integrity"]=="pass" and report["files_checked"]==34
    assert report["release_guard_scopes"]==3 and report["production_allowed"] is False
    assert snapshot(package)==before

print("PASS: скилл найден один раз, ограниченный черновой маршрут А2 и 34 файла проверены из папки другого проекта.")
