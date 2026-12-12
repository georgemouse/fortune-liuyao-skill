"""Release fault-injection tests. Fake Drive only; never requires credentials."""
import copy
import io
import json
from pathlib import Path
import sys
import unittest
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from release import (REPOSITORY, build, check_report, digest, encoded, promote,
                     publish, safe_members, MIN_TESTS)

class FakeDrive:
    def __init__(self):
        self.files={};self.names={};self.writes=[];self.fail=None
    def find(self,name):
        return {"id":self.names[name]} if name in self.names else None
    def read(self,id):
        return self.files[id]
    def write(self,name,data,mime,*,id=None):
        if self.fail==name:raise RuntimeError("injected upload/download failure")
        id=id or str(len(self.files)+1)
        self.files[id]=data;self.names[name]=id;self.writes.append(name)
        return id
    def immutable(self,name,data,mime):
        old=self.find(name)
        if old:
            if self.read(old["id"])!=data:raise ValueError("immutable conflict")
            return old["id"]
        return self.write(name,data,mime)

def fixture(letter="a"):
    sha=letter*40
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,"w") as z:z.writestr("fortune-liuyao-"+sha+"/SKILL.md","---")
    data=stream.getvalue()
    tests=[]
    for phase in ("source","extracted"):
        tests.append(dict(phase=phase,command=["python3","scripts/run_liuyao.py","--selfcheck"],
                          exit_code=0,stdout='{"status":"READY"}',stderr=""))
        tests += [dict(phase=phase,command=["python3","scripts/"+name],exit_code=0,
                       stdout="",stderr="") for name in MIN_TESTS]
    report=dict(repository=REPOSITORY,commit_sha=sha,status="passed",tests=tests,
                artifact=dict(filename="fortune-liuyao-"+sha+".zip",sha256=digest(data),size_bytes=len(data)))
    return report,data

class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.d=FakeDrive();self.r,self.data=fixture()
        self.m=publish(self.d,self.r,self.data)
    def pointer(self):
        return self.d.read(self.d.names["latest.json"])
    def test_order_and_reuse(self):
        self.assertEqual(self.d.writes[-1],"latest.json")
        initial=len(self.d.names)
        # One promotion backup is expected on the first repeat, then no more.
        publish(self.d,self.r,self.data)
        count=len(self.d.names)
        publish(self.d,self.r,self.data)
        self.assertEqual(len(self.d.names),count)
        self.assertLessEqual(count,initial+1)
        self.assertNotEqual(self.m["artifact"]["drive_file_id"],self.d.names["fortune-liuyao-latest.zip"])
    def test_failed_tests_cannot_publish(self):
        old=self.pointer()
        report,data=fixture("b");report["tests"][0]["exit_code"]=1
        with self.assertRaises(ValueError):publish(self.d,report,data)
        self.assertEqual(old,self.pointer())
    def test_missing_tests_cannot_publish(self):
        old=self.pointer()
        report,data=fixture("b");report["tests"]=report["tests"][:1]
        with self.assertRaises(ValueError):publish(self.d,report,data)
        self.assertEqual(old,self.pointer())
    def test_artifact_corruption_cannot_publish(self):
        old=self.pointer()
        report,data=fixture("b")
        with self.assertRaises(ValueError):publish(self.d,report,data+b"x")
        self.assertEqual(old,self.pointer())
    def test_failures_do_not_promote(self):
        for suffix in (".zip",".report.json",".manifest.json"):
            with self.subTest(suffix=suffix):
                old=self.pointer();report,data=fixture("b")
                self.d.fail="fortune-liuyao-"+report["commit_sha"]+suffix
                with self.assertRaises(RuntimeError):publish(self.d,report,data)
                self.assertEqual(old,self.pointer())
        self.d.fail="fortune-liuyao-latest.zip"
        with self.assertRaises(RuntimeError):publish(self.d,*fixture("c"))
        self.assertEqual(old,self.pointer())
    def test_rollback(self):
        old=self.pointer()
        publish(self.d,*fixture("b"))
        promote(self.d,self.m)
        self.assertEqual(old,self.pointer())
    def test_rollback_rejects_tampered_history(self):
        old=self.pointer()
        self.d.files[self.m["artifact"]["drive_file_id"]]+=b"x"
        with self.assertRaises(ValueError):promote(self.d,self.m)
        self.assertEqual(old,self.pointer())
    def test_zip_paths(self):
        for path in ("../session.json","/absolute","safe/.git/config","safe/session.json"):
            s=io.BytesIO()
            with zipfile.ZipFile(s,"w") as z:z.writestr(path,"x")
            with zipfile.ZipFile(s) as z:
                with self.assertRaises(ValueError):safe_members(z)

if __name__=="__main__":
    unittest.main()
