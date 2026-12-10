"""Read-only Git delta gate for the existing Klarcode Coordinator."""
import json, re, subprocess, sys
from pathlib import PurePosixPath

def git(repo, *args):
    return subprocess.check_output(["git","-c","core.hooksPath=/dev/null","-C",repo,*args])

def validate(repo, base, candidate, project, owner, expected_head):
    for sha in (base,candidate,expected_head):
        if not re.fullmatch(r"[0-9a-f]{40}",sha):
            raise ValueError("Invalid commit SHA")
    if git(repo,"rev-parse","HEAD").decode().strip()!=expected_head or base!=expected_head:
        raise ValueError("Stale base")
    if git(repo,"merge-base",base,candidate).decode().strip()!=base:
        raise ValueError("Not a descendant")
    registry=json.loads(git(repo,"show",base+":.klarcode_control/REGISTRY.json"))
    if registry.get("schema")!="mainbrain.klarcode.1":
        raise ValueError("Registry schema")
    records=registry["projects"]
    record=records[project]
    root=record["root"]
    parts=root.split("/")
    if len(parts)!=2 or parts[0]!="PROJECTS" or not parts[1] or parts[1] in (".","..") or "\\" in root or ":" in root:
        raise ValueError("Invalid root")
    if record["owner"]!=owner or record["kind"]!="LOCAL_MINI" or record.get("write_policy")!="LOCAL_MINI_ONLY":
        raise ValueError("Owner or delegated authority denied")
    if sum(1 for r in records.values() if r["root"].casefold()==root.casefold())!=1:
        raise ValueError("Duplicate root")
    raw=git(repo,"diff","--name-status","--no-renames","-z",base,candidate,"--").split(b"\0")
    changes=[]
    for i in range(0,len(raw)-1,2):
        status,p=raw[i].decode(),raw[i+1].decode("utf8","strict")
        if status not in ("A","M") or not p.startswith(root+"/"):
            raise ValueError("Forbidden delta: "+status+" "+p)
        if any(x in (".","..",".git") for x in PurePosixPath(p).parts) or "\\" in p or ":" in p:
            raise ValueError("Unsafe path")
        mode=git(repo,"ls-tree",candidate,"--",p).split(b" ",1)[0]
        if mode not in (b"100644",b"100755"):
            raise ValueError("Forbidden file mode")
        changes.append(p)
    if not changes:
        raise ValueError("Empty delta")
    return changes

if __name__=="__main__":
    try:
        print(json.dumps({"status":"PASS","paths":validate(*sys.argv[1:])}))
    except Exception as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)}))
        sys.exit(1)
