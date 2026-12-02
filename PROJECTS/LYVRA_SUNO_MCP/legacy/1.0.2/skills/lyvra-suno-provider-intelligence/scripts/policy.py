import json
from pathlib import Path
REGISTRY = json.loads((Path(__file__).resolve().parents[1]/"references/capabilities.json").read_text())["tools"]
def decision(tool, discovered, *, authenticated=False, approved=False, cost_known=False):
    if tool not in REGISTRY or tool not in discovered or not authenticated:
        return "READBACK_PENDING"
    mode=REGISTRY[tool]["policy"]
    if mode=="HOST_ONLY": return "BLOCKIERT"
    if mode=="READ_ONLY": return "READ_ALLOWED"
    if not approved or not cost_known: return "WRITE_BLOCKED"
    return "REVIEW_REQUIRED"  # host consent/scope and exact operation still required
