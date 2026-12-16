import json,struct,numpy as np, pathlib,zipfile,hashlib
D=pathlib.Path(__file__).parent
b=(D/'Cyber_Resonance_v1.glb').read_bytes(); n=struct.unpack_from('<I',b,12)[0]; g=json.loads(b[20:20+n]); buf=bytearray(b[28+n:]); old=g['nodes']; nodes=[]; pos={}; par={}; ids={}
def bone(name,p,parent=None):
 p=np.array(p,float); pos[name]=p; par[name]=parent; ids[name]=len(nodes); nodes.append({'name':name,'translation':(p-pos[parent] if parent else p).tolist()});
 if parent: nodes[ids[parent]].setdefault('children',[]).append(ids[name])
bone('Root',(0,0,0));bone('Pelvis',(0,.94,0),'Root');bone('Spine',(0,1.08,0),'Pelvis');bone('Chest',(0,1.30,0),'Spine');bone('UpperChest',(0,1.45,0),'Chest');bone('Neck',(0,1.59,0),'UpperChest');bone('Head',(0,1.66,0),'Neck')
for s,side in [(-1,'L'),(1,'R')]:
 def B(a,p,parent):bone(a+side,(s*p[0],p[1],p[2]),parent)
 B('Clavicle',(.10,1.46,0),'UpperChest'); B('UpperArm',(.245,1.45,0),'Clavicle'+side);B('Forearm',(.315,1.22,0),'UpperArm'+side);B('Hand',(.345,1,.005),'Forearm'+side)
 B('Thigh',(.115,.94,0),'Pelvis');B('Shin',(.13,.54,0),'Thigh'+side);B('Foot',(.14,.16,0),'Shin'+side);B('Toe',(.14,.055,.13),'Foot'+side)
 for f in range(5):
  x=.313+f*.023 if f<4 else .306; y=.915-.008*(1-abs(f-1.5)/2) if f<4 else .963
  parent='Hand'+side
  for k in range(3):
   name=f'Finger{f+1}_{k+1}'; B(name,(x+(.004*k if f<4 else -.012*k),y-.023*k,.015+.008*k),parent);parent=name+side
for k in range(3):bone(f'Hair{k+1}',(0,1.79-.19*k,-.115), 'Head' if k==0 else f'Hair{k}')
J=len(nodes)
def acc(a,typ,ctype=5126,target=None):
 a=np.asarray(a,dtype='<f4' if ctype==5126 else '<u2');buf.extend(b'\0'*(-len(buf)%4));o=len(buf);buf.extend(a.tobytes());v={'buffer':0,'byteOffset':o,'byteLength':a.nbytes};
 if target:v['target']=target
 vi=len(g['bufferViews']);g['bufferViews'].append(v);i=len(g['accessors']);g['accessors'].append({'bufferView':vi,'componentType':ctype,'count':len(a),'type':typ});return i
def read(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];return np.frombuffer(buf,dtype='<f4',count=a['count']*3,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3).copy()
ib=[]
for p in pos.values():m=np.eye(4);m[:3,3]=-p;ib.append(m.T.flatten())
g['skins']=[{'name':'Humanoid deformation rig','joints':list(range(J)),'skeleton':0,'inverseBindMatrices':acc(ib,'MAT4')}]
roots=[0]; total=blend=0; maxerr=0
for node in old:
 if 'mesh' not in node:continue
 name=node['name']; group=name.split('_')[0]; side=group[-1]; part=group[:-1]; rigid=False
 if group=='torso': candidates=['Pelvis','Spine','Chest','UpperChest','Neck']; rigid=not any(k in name for k in ['ribcage','waist','pelvis','abdominal']);
 elif group=='head':candidates=['Hair1','Hair2','Hair3'] if 'hair_lock' in name else ['Head'];rigid=len(candidates)==1
 else:
  parts={'upperarm':['Clavicle','UpperArm','Forearm'],'forearm':['UpperArm','Forearm','Hand'],'hand':['Hand'],'thigh':['Thigh','Shin'],'shin':['Thigh','Shin','Foot'],'foot':['Foot','Toe']}; candidates=[x+side for x in parts[part]]
  if part=='hand' and ('finger' in name or 'thumb' in name):candidates+= [k for k in ids if k.startswith('Finger') and k.endswith(side)]
  rigid=not any(k in name for k in ['elbow','knee','palm','finger','thumb','ankle'])
 for prim in g['meshes'][node['mesh']]['primitives']:
  a=prim['attributes'];v=read(a['POSITION']); N=len(v); total+=N
  P=np.array([pos[k] for k in candidates]); d=np.linalg.norm(v[:,None,:]-P[None,:,:],axis=2)
  if rigid:
   if group not in ('torso','head'): primary={'upperarm':'UpperArm','forearm':'Forearm','hand':'Hand','thigh':'Thigh','shin':'Shin','foot':'Foot'}[part]+side; chosen=candidates.index(primary)
   else:chosen=np.argmin(np.linalg.norm(v.mean(0)-P,axis=1))
   inds=np.full((N,1),chosen); w=np.ones((N,1))
  else:
   inds=np.argsort(d,axis=1)[:,:4]; dd=np.take_along_axis(d,inds,axis=1);w=1/(dd**2+.0004);w/=w.sum(1,keepdims=True)
  jj=np.zeros((N,4),np.uint16);ww=np.zeros((N,4),np.float32); jj[:,:inds.shape[1]]=np.array([ids[k] for k in candidates])[inds];ww[:,:w.shape[1]]=w;blend+=int(np.sum((ww>.001).sum(1)>1));maxerr=max(maxerr,float(abs(ww.sum(1)-1).max()));a['JOINTS_0']=acc(jj,'VEC4',5123,34962);a['WEIGHTS_0']=acc(ww,'VEC4',5126,34962)
 roots.append(len(nodes));nodes.append({'name':name,'mesh':node['mesh'],'skin':0})
g['nodes']=nodes;g['scenes']=[{'nodes':roots}];g['scene']=0
# animation channels with actual weighted deformation
an={'name':'Rig deformation test','samplers':[],'channels':[]}; ti=acc([0,1,2,3,4],'SCALAR');g['accessors'][ti].update(min=[0],max=[4])
for name,axis,angle in [('Head',[0,1,0],.22),('Chest',[0,1,0],.10),('ForearmL',[1,0,0],-.65),('ForearmR',[1,0,0],-.45),('UpperArmL',[0,0,1],-.18),('UpperArmR',[0,0,1],.18),('ThighL',[1,0,0],-.20),('ShinL',[1,0,0],.35)]+[(k,[1,0,0],.35) for k in ids if k.startswith('Finger')]:
 q=[]
 for a in [0,angle*.5,angle,angle*.5,0]:q.append(list(np.array(axis)*np.sin(a/2))+[np.cos(a/2)])
 out=acc(q,'VEC4');i=len(an['samplers']);an['samplers'].append({'input':ti,'output':out,'interpolation':'LINEAR'});an['channels'].append({'sampler':i,'target':{'node':ids[name],'path':'rotation'}})
g['animations']=[an];g['buffers'][0]['byteLength']=len(buf);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);buf+=b'\0'*(-len(buf)%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(buf),0x004e4942)+buf
p=D/'Cyber_Resonance_v2_Rig_Candidate.glb';p.write_bytes(out)
assert maxerr<1e-6 and J==56 and len(roots)==256
report=f'GLB structural checks: {J} joints, {total} weighted vertex records, {blend} multi-weight records, max normalization error {maxerr:.3g}, {len(roots)-1} meshes. SHA256 {hashlib.sha256(out).hexdigest()}\nAutomated approximate weights, not manual weight painting. V1 topology and textures unchanged. No Blender/visual deformation validation, no photorealism claim, no IK or face morphs.\n';print(report);(D/'V2_Rig_Report.txt').write_text(report)
