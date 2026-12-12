"""Verified Drive releases. Standard library only; no divination logic."""
from __future__ import annotations
import argparse
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

REPOSITORY = "https://github.com/georgemouse/fortune-liuyao-skill"
SHA = re.compile(r"^[0-9a-f]{40}$")
MIN_TESTS = {"test_standalone.py", "test_engine_golden.py", "test_chinese_locale.py"}

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2)+"\n").encode()

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def safe_members(archive):
    seen = set()
    total = 0
    for i in archive.infolist():
        p = PurePosixPath(i.filename)
        require(not p.is_absolute() and ".." not in p.parts and "\\" not in i.filename,
                "unsafe archive path")
        require(i.filename not in seen, "duplicate archive path")
        seen.add(i.filename)
        require((i.external_attr >> 16) & 0o170000 != 0o120000, "symlink in archive")
        require(not any(x in (".git", "__pycache__", ".venv") for x in p.parts),
                "excluded directory tracked")
        require(p.suffix not in (".pyc", ".pyo", ".pem", ".key"), "excluded file tracked")
        require(p.name not in ("session.json", "fact-audit.json", "report.md", ".env") and
                not p.name.endswith(("-chart.html", "-chart.md", "-report.html")),
                "possible session artifact tracked")
        total += i.file_size
        require(total <= 100*1024*1024, "archive too large")
    return archive.infolist()

def test_commands(source):
    files = sorted((source/"scripts").glob("test_*.py"))
    require(MIN_TESTS <= {p.name for p in files}, "required regression suite missing")
    return [[sys.executable, "-S", "scripts/run_liuyao.py", "--selfcheck"]] + [
        [sys.executable, "-S", str(p.relative_to(source))] for p in files
    ] + ([[sys.executable, "-S", "tools/release/test_release.py"]]
         if (source/"tools/release/test_release.py").exists() else [])

def validate(source, phase):
    # Read the Skill and verify its runtime contract before executing.
    require((source/"SKILL.md").read_text(encoding="utf-8").startswith("---"), "missing Skill")
    require((source/"vendor/lunar_python/__init__.py").is_file(), "missing vendored library")
    records = []
    with tempfile.TemporaryDirectory(prefix="release-env-") as home:
        env = {"PATH":os.environ.get("PATH",""), "HOME":home, "TMPDIR":home,
               "LANG":"C.UTF-8", "PYTHONDONTWRITEBYTECODE":"1", "PYTHONNOUSERSITE":"1"}
        for command in test_commands(source):
            result = subprocess.run(command, cwd=source, env=env, capture_output=True,
                                    text=True, timeout=300)
            record = dict(phase=phase, command=command, exit_code=result.returncode,
                          stdout=result.stdout, stderr=result.stderr)
            records.append(record)
            print(json.dumps(record, ensure_ascii=False))
            require(result.returncode == 0, "required validation failed: "+" ".join(command))
            if "--selfcheck" in command:
                require(json.loads(result.stdout).get("status") == "READY", "selfcheck not ready")
    return records

def build(source, out):
    source = Path(source).resolve(); out = Path(out).resolve(); out.mkdir(parents=True,exist_ok=True)
    sha = subprocess.check_output(["git","rev-parse","HEAD"],cwd=source,text=True).strip()
    require(SHA.fullmatch(sha), "invalid commit")
    require(not subprocess.check_output(["git","status","--porcelain","--untracked-files=no"],
                                       cwd=source,text=True).strip(), "dirty tracked source")
    raw = subprocess.check_output(["git","archive","--format=zip",sha],cwd=source)
    # Tests run in archive snapshots, never allowing generated files into the artifact.
    with tempfile.TemporaryDirectory(prefix="release-source-") as temp:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            members = safe_members(archive)
            archive.extractall(temp)
        records = validate(Path(temp),"source")
    # Deterministic ZIP from Git bytes, independent of run timestamp.
    stream = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as original, zipfile.ZipFile(
            stream,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as target:
        for member in sorted(members,key=lambda x:x.filename):
            if member.is_dir(): continue
            info=zipfile.ZipInfo("fortune-liuyao-"+sha+"/"+member.filename,(2026,1,1,0,0,0))
            info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16
            target.writestr(info,original.read(member.filename))
    artifact = stream.getvalue()
    with tempfile.TemporaryDirectory(prefix="release-extract-") as temp:
        with zipfile.ZipFile(io.BytesIO(artifact)) as archive:
            safe_members(archive); archive.extractall(temp)
        records += validate(Path(temp)/("fortune-liuyao-"+sha),"extracted")
    filename="fortune-liuyao-"+sha+".zip"
    report={"schema_version":1,"repository":REPOSITORY,"commit_sha":sha,
            "validated_at":utc(),"status":"passed","tests":records,
            "artifact":{"filename":filename,"sha256":digest(artifact),"size_bytes":len(artifact)}}
    (out/filename).write_bytes(artifact)
    (out/"report.json").write_bytes(encoded(report))
    print(json.dumps({"commit_sha":sha,"tests":len(records),"artifact":filename}))
    return report

def check_report(report, sha, artifact):
    require(report.get("repository")==REPOSITORY and report.get("commit_sha")==sha,
            "report source mismatch")
    require(report.get("status")=="passed", "validation not passed")
    tests=report.get("tests",[])
    for phase in ("source","extracted"):
        subset=[t for t in tests if t.get("phase")==phase]
        require(subset and all(t.get("exit_code")==0 for t in subset), "failed/missing test")
        names={Path(t["command"][-1]).name for t in subset if "--selfcheck" not in t["command"]}
        require(MIN_TESTS <= names, "missing required regression tests")
        checks=[t for t in subset if "--selfcheck" in t["command"]]
        require(len(checks)==1 and json.loads(checks[0]["stdout"]).get("status")=="READY",
                "missing selfcheck")
    a=report["artifact"]
    require(a["sha256"]==digest(artifact) and a["size_bytes"]==len(artifact),
            "artifact mismatch")
    with zipfile.ZipFile(io.BytesIO(artifact)) as z: safe_members(z)

class Drive:
    def __init__(self, folder):
        self.folder=folder
        values=[os.environ.get(n) for n in ("GDRIVE_CLIENT_ID","GDRIVE_CLIENT_SECRET","GDRIVE_REFRESH_TOKEN")]
        require(all(values), "Google OAuth secrets are not configured")
        body=urllib.parse.urlencode(dict(zip(
            ("client_id","client_secret","refresh_token"),values))|{"grant_type":"refresh_token"}).encode()
        # Never include credential-bearing response bodies in errors.
        self.token=json.loads(self.request("https://oauth2.googleapis.com/token",body=body,
                           authenticated=False))["access_token"]

    def request(self,url,body=None,method=None,headers=None,authenticated=True):
        h=dict(headers or {})
        if authenticated:h["Authorization"]="Bearer "+self.token
        req=urllib.request.Request(url,data=body,headers=h,method=method)
        try:
            with urllib.request.urlopen(req,timeout=120) as r:return r.read()
        except urllib.error.HTTPError as exc:
            raise RuntimeError("Google API HTTP "+str(exc.code)) from None

    def find(self,name):
        quote=lambda s:s.replace("\\","\\\\").replace("'","\\'")
        q=f"'{quote(self.folder)}' in parents and name = '{quote(name)}' and trashed = false"
        url="https://www.googleapis.com/drive/v3/files?"+urllib.parse.urlencode({
            "q":q,"fields":"files(id,name),nextPageToken","pageSize":100})
        result=json.loads(self.request(url))
        require(not result.get("nextPageToken") and len(result.get("files",[]))<=1,
                "ambiguous Drive filename")
        return result.get("files",[None])[0] if result.get("files") else None

    def read(self,id):
        return self.request("https://www.googleapis.com/drive/v3/files/"+id+"?alt=media")

    def write(self,name,data,mime,*,id=None):
        if id:
            url="https://www.googleapis.com/upload/drive/v3/files/"+id+"?uploadType=media"
            result=json.loads(self.request(url,data,"PATCH",{"Content-Type":mime}))
        else:
            boundary="fortune_release_boundary_42"
            meta=encoded({"name":name,"parents":[self.folder]})
            body=(f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode()
                  +meta+f"\r\n--{boundary}\r\nContent-Type: {mime}\r\n\r\n".encode()
                  +data+f"\r\n--{boundary}--\r\n".encode())
            result=json.loads(self.request(
                "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart",
                body,"POST",{"Content-Type":"multipart/related; boundary="+boundary}))
        require(self.read(result["id"])==data,"Drive download integrity mismatch")
        return result["id"]

    def immutable(self,name,data,mime):
        existing=self.find(name)
        if existing:
            require(self.read(existing["id"])==data,"immutable file content conflict")
            return existing["id"]
        return self.write(name,data,mime)

def check_manifest(m):
    require(m.get("schema_version")==1 and m.get("repository")==REPOSITORY and
            SHA.fullmatch(m.get("commit_sha","")), "invalid manifest source")
    require(m.get("validation",{}).get("status")=="passed" and
            m["validation"].get("selfcheck")=="passed" and
            m["validation"].get("regression_tests")=="passed", "unapproved manifest")
    require(re.fullmatch(r"[0-9a-f]{64}",m["artifact"]["sha256"]) and
            m["artifact"]["size_bytes"]>0 and m["artifact"].get("drive_file_id") and
            m["validation"].get("report_drive_file_id") and m.get("released_at"),
            "incomplete manifest")
    require(m["artifact"]["filename"]=="fortune-liuyao-"+m["commit_sha"]+".zip",
            "artifact is not version-specific")

def promote(drive, manifest):
    check_manifest(manifest)
    data=drive.read(manifest["artifact"]["drive_file_id"])
    report=json.loads(drive.read(manifest["validation"]["report_drive_file_id"]))
    check_report(report,manifest["commit_sha"],data)
    require(digest(data)==manifest["artifact"]["sha256"] and
            len(data)==manifest["artifact"]["size_bytes"],"manifest artifact mismatch")
    # latest.json remains untouched on any failure before the final write.
    latest=drive.find("latest.json")
    if latest:
        previous=drive.read(latest["id"])
        old=json.loads(previous);check_manifest(old)
        drive.immutable("promotion-backup-"+digest(previous)+".json",previous,"application/json")
    copy=drive.find("fortune-liuyao-latest.zip")
    drive.write("fortune-liuyao-latest.zip",data,"application/zip",id=copy["id"] if copy else None)
    drive.write("latest.json",encoded(manifest),"application/json",id=latest["id"] if latest else None)
    return manifest

def publish(drive, report, artifact):
    sha=report["commit_sha"];require(SHA.fullmatch(sha),"invalid SHA")
    check_report(report,sha,artifact)
    historical=drive.find("fortune-liuyao-"+sha+".manifest.json")
    if historical:
        m=json.loads(drive.read(historical["id"]))
        require(m["artifact"]["sha256"]==digest(artifact),"same commit has different bytes")
        return promote(drive,m)
    filename=report["artifact"]["filename"]
    require(filename=="fortune-liuyao-"+sha+".zip","invalid artifact name")
    artifact_id=drive.immutable(filename,artifact,"application/zip")
    report_name="fortune-liuyao-"+sha+".report.json"
    old_report=drive.find(report_name)
    if old_report:
        saved=json.loads(drive.read(old_report["id"]))
        check_report(saved,sha,artifact)
        report_id=old_report["id"]
    else:report_id=drive.immutable(report_name,encoded(report),"application/json")
    m={"schema_version":1,"repository":REPOSITORY,"commit_sha":sha,"released_at":utc(),
       "artifact":dict(report["artifact"],drive_file_id=artifact_id),
       "validation":{"status":"passed","selfcheck":"passed","regression_tests":"passed",
                     "report_drive_file_id":report_id}}
    check_manifest(m)
    drive.immutable("fortune-liuyao-"+sha+".manifest.json",encoded(m),"application/json")
    return promote(drive,m)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("build","publish","rollback"))
    p.add_argument("--source",default=".")
    p.add_argument("--out",default="dist")
    p.add_argument("--commit")
    a=p.parse_args()
    if a.action=="build":build(a.source,a.out);return
    drive=Drive(os.environ["GDRIVE_RELEASE_FOLDER_ID"])
    if a.action=="rollback":
        require(SHA.fullmatch(a.commit or ""),"rollback requires full SHA")
        saved=drive.find("fortune-liuyao-"+a.commit+".manifest.json")
        require(saved,"no approved historical manifest")
        m=promote(drive,json.loads(drive.read(saved["id"])))
    else:
        report=json.loads((Path(a.out)/"report.json").read_bytes())
        latest=drive.find("latest.json")
        if latest:
            approved=json.loads(drive.read(latest["id"]))
            check_manifest(approved)
            if approved["commit_sha"] != report["commit_sha"]:
                # Publishing cannot silently downgrade an approved version.
                check=subprocess.run(["git","merge-base","--is-ancestor",
                                      approved["commit_sha"],report["commit_sha"]],
                                     capture_output=True)
                require(check.returncode == 0, "non-forward publish; use explicit rollback")
        m=publish(drive,report,(Path(a.out)/report["artifact"]["filename"]).read_bytes())
    print(json.dumps(m,ensure_ascii=False,indent=2))

if __name__=="__main__":
    main()
