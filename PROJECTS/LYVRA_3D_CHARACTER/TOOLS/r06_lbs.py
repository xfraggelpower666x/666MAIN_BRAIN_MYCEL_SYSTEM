"""Minimal glTF/LBS edge-deformation diagnostic for LYVRA R04/R05 GLBs."""
from __future__ import annotations
import json, struct
from pathlib import Path
import numpy as np

_COMPONENTS = {5120:(np.int8,'b'),5121:(np.uint8,'B'),5122:(np.int16,'h'),5123:(np.uint16,'H'),5125:(np.uint32,'I'),5126:(np.float32,'f')}
_COUNT = {'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}

def read_glb(path):
    data = Path(path).read_bytes()
    if data[:4] != b'glTF': raise ValueError('not glb')
    jl = struct.unpack('<I', data[12:16])[0]
    j = json.loads(data[20:20+jl])
    off = 20+jl
    bl = struct.unpack('<I', data[off:off+4])[0]
    return j, data[off+8:off+8+bl]

def accessor(j, b, idx):
    a = j['accessors'][idx]
    v = j['bufferViews'][a['bufferView']]
    start = v.get('byteOffset',0) + a.get('byteOffset',0)
    dt, _ = _COMPONENTS[a['componentType']]
    n = _COUNT[a['type']]
    raw = b[start:start+a['count']*n*np.dtype(dt).itemsize]
    return a, np.frombuffer(raw, dtype=dt).reshape(a['count'], n)

def node_matrix(n):
    t = np.array(n.get('translation',[0,0,0]), dtype=np.float64)
    r = np.eye(3); s = np.ones(3)
    if 'rotation' in n:
        x,y,z,w = n['rotation']
        r = np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                      [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                      [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    if 'scale' in n: s = np.array(n['scale'], dtype=np.float64)
    m = np.eye(4); m[:3,:3] = r*s[None,:]; m[:3,3] = t
    return m

def world_matrices(nodes, root=2, overrides=None):
    overrides = overrides or {}
    children = {i:n.get('children',[]) for i,n in enumerate(nodes)}
    world = [None]*len(nodes); world[0]=np.eye(4); world[1]=np.eye(4)
    def visit(i, parent):
        m = parent @ overrides.get(i, node_matrix(nodes[i]))
        world[i] = m
        for c in children[i]: visit(c, m)
    visit(root, np.eye(4))
    return np.stack(world)

def load_first_mesh(path):
    j, b = read_glb(path)
    mesh = j['meshes'][0]; prim = mesh['primitives'][0]; a = prim['attributes']
    _, pos = accessor(j,b,a['POSITION']); _, joints = accessor(j,b,a['JOINTS_0']); _, weights = accessor(j,b,a['WEIGHTS_0'])
    skin = j['skins'][0]
    _, ibo = accessor(j,b,skin['inverseBindMatrices']); ibo = np.transpose(ibo.reshape(-1,4,4), (0,2,1))
    idxs = []
    for p in mesh['primitives']:
        if 'indices' in p:
            _, idx = accessor(j,b,p['indices']); idxs.append(idx.reshape(-1))
    return {'gltf':j,'positions':np.asarray(pos,np.float64),'joints':np.asarray(joints,np.int64),
            'weights':np.asarray(weights,np.float64),'skin_nodes':np.asarray(skin['joints'],np.int64),
            'ibo':ibo,'indices':np.concatenate(idxs) if idxs else np.array([],np.int64),'nodes':j['nodes']}

def skin_positions(pos, slots, weights, skin_nodes, ibo, world):
    node_idx = skin_nodes[slots]
    hom = np.concatenate([pos, np.ones((len(pos),1))], axis=1)
    out = np.zeros_like(pos)
    for k in range(slots.shape[1]):
        w = weights[:,k]
        if not np.any(w): continue
        m = np.einsum('nij,njk->nik', world[node_idx[:,k]], ibo[slots[:,k]])
        out += w[:,None] * np.matmul(m, hom[:,:,None])[:,:,0][:,:3]
    return out

def build_edges(indices):
    tri = indices.reshape(-1,3)
    e = np.concatenate([tri[:,[0,1]], tri[:,[1,2]], tri[:,[2,0]]], axis=0)
    return np.unique(np.sort(e, axis=1), axis=0)

def edge_metrics(rest, deformed, edges, pivot, far_m=0.15, short_m=0.005, min_rest_m=1e-5, weight_difference=None):
    ra = rest[edges[:,0]]; rb = rest[edges[:,1]]
    rest_len = np.linalg.norm(rb-ra, axis=1)
    da = deformed[edges[:,0]]; db = deformed[edges[:,1]]
    def_len = np.linalg.norm(db-da, axis=1)
    ratio = np.full(len(rest_len), np.nan)
    ok = rest_len >= min_rest_m
    ratio[ok] = def_len[ok]/rest_len[ok]
    critical = ok & ((ratio>2.0)|(ratio<0.5))
    mid = (rest[edges[:,0]] + rest[edges[:,1]])*0.5
    dist = np.linalg.norm(mid-pivot, axis=1)
    far = critical & (dist>far_m)
    short = critical & (rest_len < short_m)
    gradient = np.zeros(len(edges), bool)
    if weight_difference is not None:
        diff = weight_difference[edges[:,0]] - weight_difference[edges[:,1]]
        gradient = critical & (np.max(np.abs(diff), axis=1) > weight_difference)
    valid = np.isfinite(ratio)
    if np.any(valid):
        k = np.nanargmax(np.where(valid, ratio, -np.inf))
        worst = [int(edges[k,0]), int(edges[k,1])]; maxr = float(ratio[k])
    else:
        worst = None; maxr = float('nan')
    return {'vertices':int(len(rest)),'edges':int(len(edges)),'critical':int(critical.sum()),
            'far':int(far.sum()),'short':int(short.sum()),'gradient':int(gradient.sum()),
            'worstEdge':worst,'maxRatio':maxr,
            'maxCompressionRatio':float(np.nanmin(ratio[ok])) if np.any(ok) else float('nan')}

def rotate_x_deg(d):
    r = np.deg2rad(d); c,s = np.cos(r), np.sin(r)
    return np.array([[1,0,0,0],[0,c,-s,0],[0,s,c,0],[0,0,0,1]], dtype=np.float64)

def local_rotation_override(nodes, name, degrees):
    i = next(i for i,n in enumerate(nodes) if n.get('name')==name)
    base = node_matrix(nodes[i]); t = base[:3,3]; rot = rotate_x_deg(degrees)
    local = np.eye(4); local[:3,:3] = rot[:3,:3]; local[:3,3] = t
    return {i: local}

def analyze(path, joint_name, degrees=90, weight_difference=None):
    d = load_first_mesh(path); pos = d['positions']
    w0 = world_matrices(d['nodes'])
    rest = skin_positions(pos, d['joints'], d['weights'], d['skin_nodes'], d['ibo'], w0)
    w1 = world_matrices(d['nodes'], overrides=local_rotation_override(d['nodes'], joint_name, degrees))
    deformed = skin_positions(pos, d['joints'], d['weights'], d['skin_nodes'], d['ibo'], w1)
    pivot = w0[next(i for i,n in enumerate(d['nodes']) if n.get('name')==joint_name)][:3,3]
    edges = build_edges(d['indices'])
    return edge_metrics(rest, deformed, edges, pivot, weight_difference=weight_difference), rest, deformed, edges

if __name__ == '__main__':
    import sys
    path = sys.argv[1]; joint = sys.argv[2] if len(sys.argv)>2 else 'L_Shin'; deg = int(sys.argv[3]) if len(sys.argv)>3 else 90
    result, *_ = analyze(path, joint, deg)
    print(json.dumps(result, indent=2))
