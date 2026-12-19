import numpy as np, trimesh as t, math, json, struct, os, zipfile
from PIL import Image
from trimesh.visual.material import PBRMaterial
from trimesh.visual.texture import TextureVisuals
D=os.path.dirname(os.path.abspath(__file__)); scene=t.Scene(); groups={}; current='torso'
M={}
for name,c,met,rough,em in [('black',[.035,.025,.055,1],.35,.48,None),('metal',[.27,.23,.34,1],.85,.28,None),('edge',[.53,.47,.62,1],.8,.22,None),('pink',[.8,.015,.42,1],.2,.25,[1,.015,.65]),('cyan',[.01,.65,.9,1],.2,.22,[.01,.8,1]),('skin',[.64,.37,.31,1],0,.55,None),('hair',[.12,.075,.19,1],.25,.4,None),('strand',[.35,.22,.46,1],.35,.38,None),('white',[1,.9,1,1],0,.25,[1,.7,1])]:
 M[name]=PBRMaterial(name=name,baseColorFactor=c,metallicFactor=met,roughnessFactor=rough,emissiveFactor=em)
def add(m,mat,name):
 m.visual=TextureVisuals(material=M[mat]); n=f'{current}_{name}_{len(groups)}'; scene.add_geometry(m,node_name=n,geom_name=n); groups[n]=current
 return m
def ell(p,r,mat,name='shell',rot=0):
 m=t.creation.uv_sphere(count=[24,32]); m.apply_scale(r); m.apply_transform(t.transformations.rotation_matrix(rot,[0,0,1])); m.apply_translation(p); return add(m,mat,name)
def tube(points,r,mat,name='line'):
 points=np.array(points); vs=[]; fs=[]; N=10
 for i,p in enumerate(points):
  a=points[min(i+1,len(points)-1)]-points[max(i-1,0)]; a=a/np.linalg.norm(a); b=np.cross(a,[0,0,1] if abs(a[2])<.9 else [1,0,0]); b/=np.linalg.norm(b); c=np.cross(a,b)
  rr=r if np.isscalar(r) else r[i]
  vs.extend([p+rr*(b*np.cos(j*2*np.pi/N)+c*np.sin(j*2*np.pi/N)) for j in range(N)])
 for i in range(len(points)-1):
  for j in range(N):
   a=i*N+j;b=i*N+(j+1)%N;fs.extend([[a,b,b+N],[a,b+N,a+N]])
 fs.extend([[0,j+1,j] for j in range(1,N-1)]); k=(len(points)-1)*N;fs.extend([[k,k+j,k+j+1] for j in range(1,N-1)])
 return add(t.Trimesh(vs,fs,process=False),mat,name)
def ring(p,rx,ry,r,mat,name='ring'):
 return tube([(p[0]+rx*np.cos(a),p[1]+ry*np.sin(a),p[2]) for a in np.linspace(0,2*np.pi,65)],r,mat,name)
def armor(p,r,rot=0):
 ell(p,r,'metal',rot=rot); ell((p[0],p[1],p[2]+r[2]*.55),(r[0]*.78,r[1]*.83,r[2]*.6),'black',rot=rot)
def line(p,q,r,mat): return tube([p,q],r,mat)
# metres, Y up, front +Z
ell((0,1.30,0),(.245,.29,.145),'black','ribcage'); ell((0,1.08,0),(.16,.23,.115),'black','waist'); ell((0,.93,0),(.205,.15,.13),'black','pelvis')
for s in [-1,1]:
 armor((s*.115,1.42,.075),(.135,.115,.10),s*-.18)
 for i in range(4):
  y=1.30-i*.075; ell((s*.065,y,.102),(.067,.043,.039),'black','abdominal',s*.15)
  tube([(s*.205,y+.04,.07),(s*.155,y,.13),(s*.13,y-.045,.125)],.015,'edge')
 tube([(s*.21,1.44,.125),(s*.18,1.35,.155),(s*.12,1.32,.16),(s*.04,1.32,.16)],.009,'pink')
 tube([(s*.20,1.06,.07),(s*.15,1.13,.13),(s*.09,1.20,.135)],.018,'metal')
 tube([(s*.185,.92,.09),(s*.16,1.00,.125),(s*.12,1.025,.12)],.009,'pink')
 # back segmented plates
 for i in range(5):
  y=1.49-i*.085; ell((s*(.12-i*.011),y,-.105),(.10-i*.009,.053,.045),'metal',rot=s*.4)
 # waveforms
 for j in range(13):
  x=s*(.038+j*.012); h=.012+.034*math.exp(-((j-5)/3)**2); line((x,1.43-h,.186),(x,1.43+h,.186),.0025,'cyan')
  line((x,1.43-h,-.156),(x,1.43+h,-.156),.0025,'cyan')
for rad in [.038,.068,.093]: ring((0,1.43,.19),rad,rad,.003,'pink' if rad!=.068 else 'cyan')
for a in np.linspace(0,2*np.pi,16,endpoint=False): line((.07*np.cos(a),1.43+.07*np.sin(a),.19),(.09*np.cos(a+.13),1.43+.09*np.sin(a+.13),.19),.002,'cyan')
ell((0,1.43,.197),(.018,.018,.009),'white','core'); line((0,1.32,.177),(0,1.56,.177),.004,'pink'); line((0,1.1,-.15),(0,1.56,-.15),.005,'pink')
ell((0,1.61,0),(.071,.085,.065),'metal','collar'); line((0,1.56,.068),(0,1.66,.067),.005,'cyan')
current='head'; ell((0,1.735,0),(.092,.122,.083),'skin','head'); ell((0,1.68,.037),(.066,.065,.057),'skin','jaw')
# facial surface from supplied frontal artwork, mapped on curved face patch
im=Image.open(D+'/E6C6C88A-3134-4628-8FF0-4C759997D57B.jpeg'); print('reference size',im.size)
# front face image crop (normalized to 1024x1536 artwork)
im=im.resize((1024,1536)); crop=im.crop((460,69,565,196)); M['face']=PBRMaterial(name='Reference face',baseColorTexture=crop,metallicFactor=0,roughnessFactor=.65,doubleSided=True)
vs=[];uv=[];fs=[]
for j in range(25):
 v=j/24; y=1.665+v*.176; w=.066+.014*np.sin(v*np.pi)
 for i in range(25):
  u=i/24; x=(u*2-1)*w; z=.086*np.sqrt(max(.06,1-(x/.099)**2-((y-1.742)/.142)**2))+.003; vs.append([x,y,z]);uv.append([u,v])
for j in range(24):
 for i in range(24):
  a=j*25+i;fs.extend([[a,a+1,a+26],[a,a+26,a+25]])
m=t.Trimesh(vs,fs,process=False);m.visual=TextureVisuals(uv=uv,material=M['face']);n='head_face_reference';scene.add_geometry(m,node_name=n,geom_name=n);groups[n]=current
# hair cap plus cascading sculpted strands
ell((0,1.80,-.035),(.109,.094,.096),'hair','haircap')
for i in range(38):
 a=2*np.pi*i/38; x=.10*np.cos(a); z=-.06-.065*abs(np.sin(a)); L=.37+.23*(.5+.5*np.sin(i*2.7)); pts=[]
 for j in range(25):
  v=j/24; pts.append((x*(1+.65*v)+.023*np.sin(v*12+i),1.85-L*v,z-.04*v+.018*np.sin(v*10+i)))
 tube(pts,np.linspace(.013,.002,25),'strand' if i%4==0 else 'hair','hair_lock')
# limb groups and pivots
piv={'torso':(0,0,0),'head':(0,1.62,0)}; parents={'head':'torso'}
for s,side in [(-1,'L'),(1,'R')]:
 sh=(s*.245,1.45,0); el=(s*.315,1.22,0); wr=(s*.345,1.00,.005); hip=(s*.115,.94,0); knee=(s*.13,.54,0); ankle=(s*.14,.16,0)
 for part,p,parent in [('upperarm',sh,'torso'),('forearm',el,'upperarm'+side),('hand',wr,'forearm'+side),('thigh',hip,'torso'),('shin',knee,'thigh'+side),('foot',ankle,'shin'+side)]:piv[part+side]=p;parents[part+side]=parent
 current='upperarm'+side; ell(sh,(.105,.105,.105),'metal','shoulder'); armor((s*.275,1.36,.015),(.079,.15,.074),s*.25)
 for j in range(9):
  x=s*(.20+j*.013);h=.012+.016*np.sin(j/8*np.pi);line((x,1.46-h,.094),(x,1.46+h,.094),.0028,'pink')
 line((s*.29,1.35,.079),(s*.315,1.26,.06),.005,'cyan')
 current='forearm'+side;ell(el,(.061,.061,.061),'black','elbow');armor((s*.332,1.12,.015),(.068,.13,.066),s*.10);tube([(s*.30,1.22,.065),(s*.36,1.14,.073),(s*.345,1.015,.057)],.007,'cyan');line((s*.37,1.12,.055),(s*.355,1.025,.06),.005,'pink')
 current='hand'+side;ell(wr,(.05,.043,.045),'metal');ell((s*.345,.95,.012),(.048,.065,.03),'black','palm');ring((s*.345,.98,.045),.024,.024,.004,'pink');
 for f in range(4):
  x=s*(.313+f*.023); y=.915-.008*(1-abs(f-1.5)/2);tube([(x,y,.015),(x+s*.008,y-.038,.02),(x+s*.002,y-.061,.036)],.011,'metal','finger')
 tube([(s*.306,.963,.017),(s*.281,.932,.029),(s*.283,.91,.044)],.013,'metal','thumb')
 current='thigh'+side;armor((s*.12,.75,0),(.105,.205,.115),s*.04);tube([(s*.18,.91,.07),(s*.20,.79,.095),(s*.15,.66,.119),(s*.13,.58,.075)],.008,'pink');tube([(s*.09,.76,.116),(s*.11,.64,.12),(s*.13,.59,.10)],.005,'cyan')
 current='shin'+side;ell(knee,(.075,.078,.073),'black','knee');ell((s*.13,.54,.06),(.061,.08,.04),'metal','kneecap');ring((s*.18,.54,.07),.022,.025,.004,'pink');armor((s*.135,.36,0),(.087,.19,.085),s*.025);tube([(s*.075,.51,.069),(s*.135,.37,.09),(s*.195,.51,.069)],.006,'cyan');tube([(s*.195,.41,.052),(s*.19,.30,.063),(s*.145,.19,.055)],.006,'pink')
 for j in range(6):line((s*(.16+j*.006),.36-j*.012,.076),(s*(.16+j*.006),.29-j*.012,.076),.0025,'cyan')
 current='foot'+side;ell(ankle,(.062,.065,.06),'metal','ankle');ring((s*.14,.16,.061),.035,.035,.005,'pink');ell((s*.14,.075,.05),(.075,.067,.137),'black','boot');ell((s*.14,.075,.114),(.073,.045,.078),'metal','toe');ell((s*.14,.027,.05),(.078,.024,.14),'metal','sole');line((s*.19,.035,.158),(s*.09,.035,.158),.005,'pink')
# export and add articulated hierarchy with transform compensation and embedded idle animation
raw=scene.export(file_type='glb'); jl,jt=struct.unpack_from('<II',raw,12); g=json.loads(raw[20:20+jl]); off=20+jl; bl,bt=struct.unpack_from('<II',raw,off); binary=bytearray(raw[off+8:off+8+bl]); nodes=g['nodes']; oldroots=g['scenes'][0]['nodes']; idx={}
for name,p in piv.items():
 parent=parents.get(name); pp=np.array(piv[parent]) if parent else np.zeros(3); idx[name]=len(nodes); nodes.append({'name':'joint_'+name,'translation':(np.array(p)-pp).tolist(),'children':[]})
for name,parent in parents.items():nodes[idx[parent]]['children'].append(idx[name])
for i,node in enumerate(nodes[:min(idx.values())]):
 name=node.get('name'); group=groups.get(name)
 if group:
  node.pop('matrix',None);node['translation']=(-np.array(piv[group])).tolist();nodes[idx[group]]['children'].append(i)
g['scenes'][0]['nodes']=[idx['torso']]
def accessor(a,typ):
 a=np.asarray(a,dtype='<f4'); start=len(binary);binary.extend(a.tobytes());v=len(g['bufferViews']);g['bufferViews'].append({'buffer':0,'byteOffset':start,'byteLength':a.nbytes}); k=len(g['accessors']); d={'bufferView':v,'componentType':5126,'count':len(a),'type':typ};
 if typ=='SCALAR':d.update(min=[float(a.min())],max=[float(a.max())]);
 g['accessors'].append(d);return k
an={'name':'Idle — subtle articulated movement','samplers':[],'channels':[]}; ti=accessor([0,1.5,3],'SCALAR')
for name,axis,angle in [('head',[0,1,0],.07),('upperarmL',[0,0,1],.035),('upperarmR',[0,0,1],-.035),('forearmL',[1,0,0],.05),('forearmR',[1,0,0],.05)]:
 q=[[0,0,0,1],list(np.array(axis)*np.sin(angle/2))+[float(np.cos(angle/2))],[0,0,0,1]]; out=accessor(q,'VEC4'); k=len(an['samplers']);an['samplers'].append({'input':ti,'output':out,'interpolation':'LINEAR'});an['channels'].append({'sampler':k,'target':{'node':idx[name],'path':'rotation'}})
# Restore the emission extension present in the archived V1 model.
for material in g['materials']:
 if material.get('name') in ('pink','cyan','white'):
  material.setdefault('extensions',{})['KHR_materials_emissive_strength']={'emissiveStrength':3.0}
g['animations']=[an];g['extensionsUsed']=['KHR_materials_emissive_strength'];g['buffers'][0]['byteLength']=len(binary); js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);binary+=b'\0'*(-len(binary)%4);data=struct.pack('<4sII',b'glTF',2,12+8+len(js)+8+len(binary))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(binary),0x004e4942)+binary
path=D+'/Cyber_Resonance_v1.glb';open(path,'wb').write(data); check=t.load(path,force='scene'); print('verified',len(check.geometry),check.bounds,os.path.getsize(path),len(idx),len(g['animations']))
