"""Isolated local candidate publication. Never pushes or advances production."""
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from .engine import Manager, GateError, valid_project
from .storage_guardian import git
from .storage_guardian_r02 import validate

def run(repo, *args):
    return git(str(repo), *args).decode().strip()

def publish_ref(repo, base, base_ref, target, candidate):
    """Atomically verify the original branch revision and create the new ref."""
    if run(repo,"symbolic-ref","-q","HEAD")!=base_ref:
        raise GateError("Checked out branch changed")
    payload=("start\nverify "+base_ref+" "+base+"\ncreate "+target+" "+candidate+"\nprepare\ncommit\n").encode()
    subprocess.run(["git","-c","core.hooksPath=/dev/null","-C",str(repo),"update-ref","--stdin"],input=payload,check=True,capture_output=True)

def publish(repo, base, branch, project, owner, source, expected_pointer):
    repo=Path(repo).resolve()
    source=Path(source).resolve()
    valid_project(project)
    if not re.fullmatch(r"[0-9a-f]{40}",base):
        raise GateError("Invalid base SHA")
    if not re.fullmatch(r"recovery/klarcode-[A-Za-z0-9_-]+",branch):
        raise GateError("Only isolated Klarcode candidate branches allowed")
    if run(repo,"rev-parse","--show-toplevel")!=str(repo):
        raise GateError("Repository root required")
    if run(repo,"rev-parse","HEAD")!=base or run(repo,"status","--porcelain","--untracked-files=all"):
        raise GateError("Stale or dirty base")
    base_ref=run(repo,"symbolic-ref","-q","HEAD")
    if not base_ref.startswith("refs/heads/"):
        raise GateError("Named source branch required")
    target="refs/heads/"+branch
    if subprocess.run(["git","-c","core.hooksPath=/dev/null","-C",str(repo),"show-ref","--verify","--quiet",target]).returncode!=1:
        raise GateError("Candidate ref already exists or cannot be checked")
    with tempfile.TemporaryDirectory(prefix="klarcode-candidate-") as tmp:
        stage=Path(tmp)/"stage"
        # Independent clone; no hooks, no remote publication.
        run(repo,"-c","core.hooksPath=/dev/null","clone","--no-local","--no-checkout","--",str(repo),str(stage))
        run(stage,"-c","core.hooksPath=/dev/null","checkout","--detach",base)
        manager=Manager(stage)
        record,root=manager.record(project)
        if record["kind"]!="LOCAL_MINI" or record["owner"]!=owner:
            raise GateError("Native owner handoff required")
        # Export only registry and the registered project into non-Git staging.
        offline=Path(tmp)/"offline"
        (offline/".klarcode_control").mkdir(parents=True)
        shutil.copy2(manager.registry_file,offline/".klarcode_control/REGISTRY.json")
        dest=offline/"PROJECTS"/project
        dest.parent.mkdir()
        shutil.copytree(root,dest,symlinks=True)
        local=Manager(offline)
        receipt=local.save(project,source,owner=owner,expected_pointer=expected_pointer)
        release=receipt["release"]
        relpath="PROJECTS/"+project+"/releases/"+release
        shutil.copytree(dest/"releases"/release,stage/relpath,symlinks=True)
        run(stage,"add","--",relpath)
        run(stage,"-c","core.hooksPath=/dev/null","-c","user.name=Klarcode Candidate","-c","user.email=klarcode@example.invalid","-c","commit.gpgsign=false","commit","-m","Klarcode immutable body")
        body=run(stage,"rev-parse","HEAD")
        # Verify every staged release byte against the actual committed blob.
        for f in (dest/"releases"/release).rglob("*"):
            if f.is_file():
                relative=f.relative_to(offline).as_posix()
                if git(str(stage),"show",body+":"+relative)!=f.read_bytes():
                    raise GateError("Committed body readback mismatch")
        pointer="PROJECTS/"+project+"/CURRENT.json"
        shutil.copy2(dest/"CURRENT.json",stage/pointer)
        run(stage,"add","--",pointer)
        run(stage,"-c","core.hooksPath=/dev/null","-c","user.name=Klarcode Candidate","-c","user.email=klarcode@example.invalid","-c","commit.gpgsign=false","commit","-m","Klarcode candidate pointer last")
        candidate=run(stage,"rev-parse","HEAD")
        if git(str(stage),"show",candidate+":"+pointer)!=(dest/"CURRENT.json").read_bytes():
            raise GateError("Pointer readback mismatch")
        run(stage,"checkout","--detach",base)
        paths=validate(str(stage),base,candidate,project,owner,base)
        # Import objects only; publish new local candidate ref atomically.
        run(repo,"fetch","--no-tags","--no-write-fetch-head",str(stage),candidate)
        if run(repo,"rev-parse","HEAD")!=base:
            raise GateError("Base moved during staging")
        publish_ref(repo,base,base_ref,target,candidate)
        if run(repo,"rev-parse",target)!=candidate:
            raise GateError("Candidate ref readback mismatch")
        return {"status":"CANDIDATE_VERIFIED","base":base,"body":body,"candidate":candidate,"ref":target,"paths":paths,"production_published":False}
