const fs=require('node:fs');
const assert=require('node:assert/strict');
const crypto=require('node:crypto');
const path=require('node:path');
// Separate Quad-Arbeitsgeometrie; keine Änderung des V4-Modells.
const input=process.argv[2], output=process.argv[3];
assert(input&&output,'Usage: node torso_r07.cjs V4.glb output.obj');
const raw=fs.readFileSync(input);
const hash=crypto.createHash('sha256').update(raw).digest('hex');
assert.equal(hash,'568e7103aa009e2a2877f4dd0504b94bc7f125ccc8d19e7cbd6b1805b0bd11e1');
const g=JSON.parse(raw.subarray(20,20+raw.readUInt32LE(12)));
for(const name of ['torso_ribcage_0','torso_waist_1','torso_pelvis_2']) assert(g.nodes.some(n=>n.name===name));
// Y-up, Meter; angenäherte Querschnitte aus V1-Quellgeometrie.
const rings=[[.83,.15,.105],[.93,.205,.13],[1.02,.185,.12],[1.08,.16,.115],[1.16,.175,.12],[1.24,.215,.135],[1.30,.245,.145],[1.38,.235,.14],[1.46,.21,.115],[1.51,.13,.09],[1.59,.07,.065]];
const N=48, V=[],F=[],edges=new Map();
for(const [y,x,z] of rings)for(let i=0;i<N;i++){const a=2*Math.PI*i/N;V.push([x*Math.cos(a),y,z*Math.sin(a)]);}
for(let r=0;r<rings.length-1;r++)for(let i=0;i<N;i++){const j=(i+1)%N;F.push([r*N+i,(r+1)*N+i,(r+1)*N+j,r*N+j]);}
for(const f of F){assert.equal(new Set(f).size,4);for(let i=0;i<4;i++){const a=f[i],b=f[(i+1)%4],key=[a,b].sort((a,b)=>a-b).join(':');edges.set(key,(edges.get(key)||0)+1);}}
assert(V.flat().every(Number.isFinite));assert([...edges.values()].every(n=>n===1||n===2));assert.equal([...edges.values()].filter(n=>n===1).length,2*N);assert.equal(V.length-edges.size+F.length,0);
const obj=['# R07 torso prototype - open neck and hip, no rig or skin','o R07_torso_quad',...V.map(v=>'v '+v.map(n=>n.toFixed(7)).join(' ')),...F.map(f=>'f '+f.map(i=>i+1).join(' '))].join('\n')+'\n';
assert.notEqual(path.resolve(input),path.resolve(output));fs.writeFileSync(output,obj,{flag:'wx'});
assert.equal(crypto.createHash('sha256').update(fs.readFileSync(input)).digest('hex'),hash);
console.log(JSON.stringify({inputSHA256:hash,vertices:V.length,quads:F.length,edges:edges.size,boundaryEdges:2*N,euler:0,outputSHA256:crypto.createHash('sha256').update(obj).digest('hex'),status:'prototype structural pass; visual fit and rig pending'},null,2));
