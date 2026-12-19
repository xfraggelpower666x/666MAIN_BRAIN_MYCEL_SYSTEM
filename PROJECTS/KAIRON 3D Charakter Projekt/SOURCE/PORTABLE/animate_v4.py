import json,struct,pathlib,numpy as np,hashlib,zipfile,copy
D=pathlib.Path(__file__).parent
src=D/'Cyber_Resonance_v3_Weight_Repair.glb'; raw=src.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]; g=json.loads(raw[20:20+n]); b=bytearray(raw[28+n:]); orig=copy.deepcopy(g); oldbin=bytes(b); names={x['name']:i for i,x in enumerate(g['nodes'])}
def add(a,typ,target=None):
 a=np.asarray(a,dtype='<f4'); b.extend(b'\0'*(-len(b)%4)); off=len(b); b.extend(a.tobytes()); v={'buffer':0,'byteOffset':off,'byteLength':a.nbytes};
 if target:v['target']=target
 vi=len(g['bufferViews']);g['bufferViews'].append(v); i=len(g['accessors']);g['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(a),'type':typ});return i
def read(i):
 a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];k={'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']];return np.frombuffer(b,dtype='<f4',count=a['count']*k,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,k).copy()
def clip(name,dur,tracks):
 t=np.linspace(0,dur,65); phase=t/dur*2*np.pi; ti=add(t,'SCALAR');g['accessors'][ti].update(min=[0],max=[dur]); an={'name':name,'samplers':[],'channels':[]}
 for bone,path,values in tracks(phase):
  a=np.asarray(values); out=add(a,'VEC4' if path=='rotation' else 'VEC3');i=len(an['samplers']);an['samplers'].append({'input':ti,'output':out,'interpolation':'LINEAR'});an['channels'].append({'sampler':i,'target':{'node':names[bone],'path':path}})
 g['animations'].append(an)
def rot(bone,axis,a):
 a=np.asarray(a); return bone,'rotation',np.column_stack([np.sin(a/2)[:,None]*np.asarray(axis),np.cos(a/2)])
def motion(p,amp,run=False):
 s=np.sin(p); c=np.cos(p); yield 'Root','translation',np.column_stack([.012*s,.025*(1-np.cos(2*p))*(1.7 if run else 1),0*s]);yield rot('Chest',[0,1,0],.09*s);yield rot('Head',[0,1,0],-.06*s)
 for side,sign in [('L',1),('R',-1)]:
  q=p+(0 if sign==1 else np.pi);yield rot('Thigh'+side,[1,0,0],amp*np.sin(q));yield rot('Shin'+side,[1,0,0],np.maximum(0,-np.sin(q))*(.95 if run else .55));yield rot('Foot'+side,[1,0,0],-.19*np.cos(q));yield rot('UpperArm'+side,[1,0,0],-.65*amp*np.sin(q));yield rot('Forearm'+side,[1,0,0],-.25-.2*(1+np.cos(q)))
 for k in range(1,4):yield rot('Hair'+str(k),[1,0,0],.05*np.sin(p-k*.5))
def idle(p):
 yield rot('Chest',[1,0,0],.025*np.sin(p));yield rot('Head',[0,1,0],.10*np.sin(p));yield rot('Spine',[0,0,1],.025*np.sin(p));
 for side,sign in [('L',1),('R',-1)]:yield rot('UpperArm'+side,[0,0,1],sign*.035*np.sin(p));yield rot('Forearm'+side,[1,0,0],-.08-.035*np.cos(p))
def dance(p):
 yield 'Root','translation',np.column_stack([.045*np.sin(p),.025*(1-np.cos(4*p)),0*p]);yield rot('Pelvis',[0,1,0],.17*np.sin(p));yield rot('Chest',[0,1,0],-.22*np.sin(p));yield rot('Head',[0,0,1],.10*np.sin(2*p))
 for side,sign in [('L',1),('R',-1)]:
  yield rot('UpperArm'+side,[0,0,1],sign*(.35+.23*np.sin(p*2+sign)));yield rot('Forearm'+side,[1,0,0],-.7-.35*np.cos(p+sign));yield rot('Thigh'+side,[1,0,0],.12*np.sin(p+sign));yield rot('Shin'+side,[1,0,0],.18+.13*np.cos(2*p+sign))
clip('Idle breathing',4,idle);clip('Walk in place prototype',1.2,lambda p:motion(p,.36));clip('Run in place prototype',.8,lambda p:motion(p,.65,True));clip('Cyber dance prototype',4,dance)
# The face is a textured open patch, not anatomical eyes/lips. Only localized surface-expression prototypes are defensible.
node=g['nodes'][names['head_face_reference']]; mesh=g['meshes'][node['mesh']]; labels=['Brow lift prototype','Mouth corner lift prototype'];
for prim in mesh['primitives']:
 v=read(prim['attributes']['POSITION']);x,y,z=v.T; targets=[]
 for center,dy,sx,sy in [(1.785,.004,.060,.018),(1.710,.004,.050,.014)]:
  w=np.exp(-((y-center)/sy)**2-((abs(x)-.025)/sx)**2);w*=np.clip((.066-abs(x))/.018,0,1); d=np.zeros_like(v);d[:,1]=dy*w; idx=add(d,'VEC3',34962);g['accessors'][idx].update(min=d.min(0).tolist(),max=d.max(0).tolist());targets.append({'POSITION':idx})
 prim['targets']=targets
mesh['weights']=[0,0];mesh.setdefault('extras',{})['targetNames']=labels
# Append expression preview clip
an={'name':'Surface expression preview','samplers':[],'channels':[]};t=add([0,1,2,3,4],'SCALAR');g['accessors'][t].update(min=[0],max=[4]);o=add([0,0,1,0,0,1,1,1,0,0],'SCALAR');an['samplers'].append({'input':t,'output':o,'interpolation':'LINEAR'});an['channels'].append({'sampler':0,'target':{'node':names['head_face_reference'],'path':'weights'}});g['animations'].append(an)
assert bytes(b[:len(oldbin)])==oldbin and g['skins']==orig['skins'] and g['nodes']==orig['nodes'] and g['materials']==orig['materials']
for a in g['animations'][len(orig['animations']):]:
 for c in a['channels']:
  s=a['samplers'][c['sampler']];t=read(s['input']);v=read(s['output']);assert np.all(np.diff(t[:,0])>0) and np.isfinite(v).all();assert len(v)==len(t)*(2 if c['target']['path']=='weights' else 1)
  if c['target']['path']=='rotation':assert np.max(abs(np.linalg.norm(v,axis=1)-1))<1e-6
  if c['target']['path']!='weights':assert np.allclose(v[0],v[-1],atol=1e-6)
g['buffers'][0]['byteLength']=len(b);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);b+=b'\0'*(-len(b)%4);out=struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(b),0x004e4942)+b
p=D/'Cyber_Resonance_v4_Animation.glb';p.write_bytes(out);r=p.read_bytes();assert struct.unpack_from('<I',r,8)[0]==len(r); gg=json.loads(r[20:20+struct.unpack_from('<I',r,12)[0]]);assert len(gg['animations'])==6
report=D/'V4_Report.txt';report.write_text('V4 structural regression PASS\nOriginal binary prefix, nodes, skins and materials unchanged. 5 new clips, 2 surface morph prototypes. Normalized quaternions, finite outputs, monotonic times, matching counts, body loop endpoint checks PASS.\nNo visual validation, foot contact/IK, anatomical facial topology, or photorealism. Face is a textured patch; no actual blinking or lip sync.\nSHA256 '+hashlib.sha256(r).hexdigest()+'\n')
with zipfile.ZipFile(D/'Cyber_Resonance_v4_Development.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in [p,report,D/'animate_v4.py',D/'Cyber_Resonance_v3_Development.zip']:z.write(f,f.name)
with zipfile.ZipFile(D/'Cyber_Resonance_v4_Development.zip') as z:assert z.testzip() is None
print(report.read_text(),len(r),len(g['animations']),len(g['meshes']))
