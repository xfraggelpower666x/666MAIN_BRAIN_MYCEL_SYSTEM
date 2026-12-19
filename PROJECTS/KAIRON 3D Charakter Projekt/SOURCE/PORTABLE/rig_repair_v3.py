import json,struct,pathlib,numpy as np,hashlib,zipfile
D=pathlib.Path(__file__).parent
src=D/'Cyber_Resonance_v2_Rig_Candidate.glb'; raw=src.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]; g=json.loads(raw[20:20+n]); b=bytearray(raw[28+n:]); nodes=g['nodes']; names={x['name']:i for i,x in enumerate(nodes)}; J=g['skins'][0]['joints']; pos={}; parent={c:i for i,x in enumerate(nodes) for c in x.get('children',[])}
for i in J: pos[i]=np.array(nodes[i].get('translation',[0,0,0]))+pos.get(parent.get(i),0)
def arr(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]; dt={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']]; k={'VEC3':3,'VEC4':4,'SCALAR':1,'MAT4':16}[a['type']];return np.frombuffer(b,dtype=dt,count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k).copy()
def put(i,a):
 v=g['bufferViews'][g['accessors'][i]['bufferView']];o=v.get('byteOffset',0)+g['accessors'][i].get('byteOffset',0); data=a.tobytes();b[o:o+len(data)]=data
counts={'fingers':0,'hair':0,'armor':0,'joints':0}; changed=0
for node in nodes:
 if 'mesh' not in node:continue
 name=node['name']; group=name.split('_')[0]; side=group[-1]; part=group[:-1]
 for p in g['meshes'][node['mesh']]['primitives']:
  a=p['attributes'];v=arr(a['POSITION']); oldj=arr(a['JOINTS_0']);oldw=arr(a['WEIGHTS_0']);j=oldj.copy();w=oldw.copy(); candidates=None; rigid=False
  if part=='hand' and ('finger' in name or 'thumb' in name):
   f=5 if 'thumb' in name else min(range(1,5),key=lambda f:abs(abs(v.mean(0)[0])-(.313+(f-1)*.023)))
   candidates=[names[f'Finger{f}_{k}{side}'] for k in (1,2,3)];counts['fingers']+=1
  elif 'hair_lock' in name: candidates=[names[f'Hair{k}'] for k in (1,2,3)];counts['hair']+=1
  elif part in ('shin','foot','forearm') and ('kneecap' in name or 'ankle' in name):
   candidates=[names[{'shin':'Shin','foot':'Foot','forearm':'Forearm'}[part]+side]];rigid=True;counts['armor']+=1
  elif any(k in name for k in ('elbow','knee','palm')):
   candidates=list(dict.fromkeys(oldj[oldw>0].tolist()));counts['joints']+=1
  if candidates is not None:
   # Distance to actual outgoing bone segment; terminal joints use incoming direction.
   ds=[]
   for k in candidates:
    start=pos[k]; children=[c for c in nodes[k].get('children',[]) if c in candidates]; end=pos[children[0]] if children else start+(start-pos[parent[k]])*.65
    d=end-start; t=np.clip((v-start)@d/max(d@d,1e-12),0,1);ds.append(np.linalg.norm(v-start-t[:,None]*d,axis=1))
   ds=np.array(ds).T; idx=np.argsort(ds,axis=1)[:,:min(4,len(candidates))]; ww=1/(np.take_along_axis(ds,idx,axis=1)**2+.00008);ww/=ww.sum(1,keepdims=True)
   j[:]=0;w[:]=0;j[:,:idx.shape[1]]=np.array(candidates)[idx];w[:,:idx.shape[1]]=ww
   changed+=int(np.sum(np.any(j!=oldj,axis=1)|np.any(abs(w-oldw)>1e-6,axis=1)));put(a['JOINTS_0'],j);put(a['WEIGHTS_0'],w)
# Regression: weights, joint bounds, bind pose, unchanged position data.
maxerr=0; total=0
for m in g['meshes']:
 for p in m['primitives']:
  a=p['attributes'];j=arr(a['JOINTS_0']);w=arr(a['WEIGHTS_0']);v=arr(a['POSITION']);assert np.isfinite(w).all() and (w>=0).all() and j.max()<len(J);maxerr=max(maxerr,float(abs(w.sum(1)-1).max()));total+=len(v)
assert maxerr<1e-6
js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b
p=D/'Cyber_Resonance_v3_Weight_Repair.glb';p.write_bytes(out)
import trimesh
s=trimesh.load(p,force='scene');assert len(s.geometry)==255
report=f'V3 Weight Repair\n{counts}\nChanged vertex records: {changed}\nTotal: {total}\nNormalization error: {maxerr}\nMeshes reloaded: {len(s.geometry)}\nSHA256: {hashlib.sha256(out).hexdigest()}\nAutomated approximate correction; no visual acceptance, no photorealism or retopology.\n';print(report);(D/'V3_Weight_Report.txt').write_text(report)
with zipfile.ZipFile(D/'Cyber_Resonance_v3_Development.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in [p,src,D/'rig_repair_v3.py',D/'V3_Weight_Report.txt',D/'Cyber_Resonance_3D_Paket_v1.zip',D/'upgrade_rig_v2.py']:z.write(f,f.name)
