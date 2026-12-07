"""R02: stricter project root binding and commit-sequence gate.
Native delegated writes and production promotion are intentionally fail-closed.
This module is a read-only candidate gate, not a server-side authorization service.
"""
import json
from .storage_guardian import git, validate as validate_r01

def validate(repo, base, candidate, project, owner, expected_head):
    registry=json.loads(git(repo,"show",base+":.klarcode_control/REGISTRY.json"))
    records=registry["projects"]
    record=records[project]
    root=record["root"]
    if root!="PROJECTS/"+project:
        raise ValueError("Project identity/root mismatch")
    if record.get("kind")!="LOCAL_MINI":
        raise ValueError("Native owner handoff required; no promotion")
    paths=validate_r01(repo,base,candidate,project,owner,expected_head)
    prefix=root+"/"
    pointer=prefix+record.get("native_pointer","CURRENT.json")
    if pointer!=prefix+"CURRENT.json":
        raise ValueError("Unexpected local pointer")
    commits=git(repo,"rev-list","--reverse",base+".."+candidate).decode().splitlines()
    parent=base
    pointer_seen=False
    for commit in commits:
        parents=git(repo,"show","-s","--format=%P",commit).decode().split()
        if parents!=[parent]:
            raise ValueError("Nonlinear candidate history")
        delta=git(repo,"diff","--name-status","--no-renames","-z",parent,commit,"--").split(b"\0")
        for i in range(0,len(delta)-1,2):
            status,path=delta[i].decode(),delta[i+1].decode("utf8","strict")
            if status not in ("A","M") or not path.startswith(prefix):
                raise ValueError("Intermediate forbidden delta")
            if pointer_seen:
                raise ValueError("Mutation after pointer")
            if path==pointer:
                if commit!=candidate or len(delta)!=3:
                    raise ValueError("Pointer must be sole last commit")
                pointer_seen=True
            mode=git(repo,"ls-tree",commit,"--",path).split(b" ",1)[0]
            if mode not in (b"100644",b"100755"):
                raise ValueError("Intermediate forbidden mode")
        parent=commit
    if not pointer_seen:
        raise ValueError("Pointer publication missing")
    return paths

def production_promotion(*args, **kwargs):
    raise ValueError("Production HOLD: server-side protection and independent native authorization required")
