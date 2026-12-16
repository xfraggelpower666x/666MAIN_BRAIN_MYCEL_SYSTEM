'use strict';
function build(){
 const N=48,rings=[[.83,.15,.105],[.93,.205,.13],[1.02,.185,.12],[1.08,.16,.115],[1.16,.175,.12],[1.24,.215,.135],[1.30,.245,.145],[1.38,.235,.14],[1.46,.21,.115],[1.51,.13,.09],[1.59,.07,.065]];
 const V=[],F=[],patches=[{name:"shoulder_R",r0:7,r1:9,i0:44,width:8,side:1,dy:-.025,dx:.075},{name:"shoulder_L",r0:7,r1:9,i0:20,width:8,side:-1,dy:-.025,dx:.075},{name:"hip_R",r0:1,r1:3,i0:44,width:8,side:1,dy:-.10,dx:.035},{name:"hip_L",r0:1,r1:3,i0:20,width:8,side:-1,dy:-.10,dx:.035}];
 const check=(v,m)=>{if(!v)throw Error(m)};
 const key=(a,b)=>a<b?a+":"+b:b+":"+a;
 const idx=(r,i)=>r*N+(i+N)%N;
 const removed=patches.map(()=>[]);
 for(const [y,x,z] of rings)for(let i=0;i<N;i++){const a=2*Math.PI*i/N;V.push([x*Math.cos(a),y,z*Math.sin(a)].map(n=>Number(n.toFixed(7))))}
 for(let r=0;r<10;r++)for(let i=0;i<N;i++){const f=[idx(r,i),idx(r+1,i),idx(r+1,i+1),idx(r,i+1)];const p=patches.findIndex(p=>r>=p.r0&&r<p.r1&&(i-p.i0+N)%N<p.width);if(p<0)F.push(f);else removed[p].push(f)}
 const sockets=[];
 for(let k=0;k<patches.length;k++){
  const p=patches[k],e=new Map();
  for(const f of removed[k])for(let i=0;i<4;i++){const a=f[i],b=f[(i+1)%4],q=key(a,b);if(e.has(q))e.delete(q);else e.set(q,[a,b])}
  const next=new Map([...e.values()]);const start=next.keys().next().value,loop=[start];let v=next.get(start);while(v!==start){check(v!==undefined&&!loop.includes(v),"invalid patch loop");loop.push(v);v=next.get(v)}check(loop.length===e.size,"patch loop size");
  const center=[0,1,2].map(j=>loop.reduce((s,i)=>s+V[i][j],0)/loop.length);
  let prev=loop;
  for(let step=1;step<=2;step++){const t=step/2,ring=loop.map(i=>{const a=V[i];const n=V.length;V.push([center[0]+(a[0]-center[0])*(1-.45*t)+p.side*p.dx*t,center[1]+(a[1]-center[1])*(1-.35*t)+p.dy*t,center[2]+(a[2]-center[2])*(1-.15*t)]);return n});for(let i=0;i<prev.length;i++){const j=(i+1)%prev.length;F.push([prev[i],prev[j],ring[j],ring[i]])}prev=ring}
  sockets.push({name:p.name,vertices:prev.map(i=>i+1),center:prev.reduce((a,i)=>a.map((x,j)=>x+V[i][j]/prev.length),[0,0,0])});
 }
 const edges=new Map(),used=new Set();
 const area=(a,b,c)=>{const u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]);return Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])/2};
 let minArea=Infinity;
 for(const f of F){check(new Set(f).size===4,"duplicate vertex");const a=area(V[f[0]],V[f[1]],V[f[2]]),b=area(V[f[0]],V[f[2]],V[f[3]]);minArea=Math.min(minArea,a,b);check(a>1e-10&&b>1e-10,"degenerate face");for(let i=0;i<4;i++){const a=f[i],b=f[(i+1)%4];used.add(a);const q=key(a,b);if(!edges.has(q))edges.set(q,[]);edges.get(q).push([a,b])}}
 check(V.flat().every(Number.isFinite),"nonfinite");const boundary=new Map(),adj=new Map();const add=(m,a,b)=>{if(!m.has(a))m.set(a,[]);m.get(a).push(b)};
 for(const e of edges.values()){check(e.length===1||e.length===2,"nonmanifold edge");const [a,b]=e[0];add(adj,a,b);add(adj,b,a);if(e.length===2)check(e[1][0]===b&&e[1][1]===a,"winding");else{add(boundary,a,b);add(boundary,b,a)}}
 function components(m){const seen=new Set(),sizes=[];for(const k of m.keys()){if(seen.has(k))continue;let stack=[k],n=0;seen.add(k);while(stack.length){let a=stack.pop();n++;for(const b of m.get(a)||[])if(!seen.has(b)){seen.add(b);stack.push(b)}}sizes.push(n)}return sizes.sort((a,b)=>a-b)}
 check([...boundary.values()].every(x=>x.length===2),"boundary degree");const loops=components(boundary);check(loops.join(",")==="20,20,20,20,48,48","boundary loops");check(components(adj).length===1,"disconnected");check(used.size-edges.size+F.length===-4,"euler");
 // Remove unreferenced vertices left inside cutouts, preserving all used coordinates.
 const ids=[...used].sort((a,b)=>a-b), remap=new Map(ids.map((x,i)=>[x,i+1]));
 for(const s of sockets)s.vertices=s.vertices.map(i=>remap.get(i-1));
 const obj=["# R07.2 parametric socket prototype; no anatomical fit claim","o R072_torso_sockets",...ids.map(i=>"v "+V[i].map(n=>n.toFixed(7)).join(" ")),...F.map(f=>"f "+f.map(i=>remap.get(i)).join(" "))].join("\n")+"\n";
 return {obj,report:{vertices:used.size,quads:F.length,edges:edges.size,boundaryLoops:loops,euler:-4,connectedComponents:1,minTriangleArea:minArea,sockets,status:"structural prototype; intersection, fit, UV and skinning untested"}};
}
module.exports=build;
if(require.main===module){const fs=require('node:fs');const path=require('node:path');const out=process.argv[2];if(!out)throw Error('Usage: node sockets_r072.cjs output.obj');const r=build();fs.writeFileSync(out,r.obj,{flag:'wx'});console.log(JSON.stringify(r.report,null,2));}
