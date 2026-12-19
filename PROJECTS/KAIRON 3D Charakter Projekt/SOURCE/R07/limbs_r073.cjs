'use strict';
function build(obj,report){
 const V=[],F=[],check=(x,m)=>{if(!x)throw Error(m)},key=(a,b)=>a<b?a+":"+b:b+":"+a;
 for(const l of obj.split(/\r?\n/)){if(l.startsWith("v "))V.push(l.trim().split(/\s+/).slice(1).map(Number));if(l.startsWith("f "))F.push(l.trim().split(/\s+/).slice(1).map(x=>Number(x)-1))}
 check(V.length===660&&F.length===576,"base counts");
 const baseV=V.length,baseF=F.length,ports=[];
 const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{let n=Math.hypot(...a);check(n>1e-10,"zero axis");return a.map(x=>x/n)},avg=l=>[0,1,2].map(j=>l.reduce((s,i)=>s+V[i][j],0)/l.length);
 const edgeMap=()=>{const E=new Map();for(const f of F)for(let i=0;i<4;i++){const a=f[i],b=f[(i+1)%4],k=key(a,b);if(!E.has(k))E.set(k,[]);E.get(k).push([a,b])}return E};
 for(const s of report.sockets){
  const side=s.name.endsWith("_R")?1:-1,arm=s.name.startsWith("shoulder"),start=s.vertices.map(i=>i-1),c=avg(start),E=edgeMap();
  check(start.length===20&&new Set(start).size===20,"socket");
  // Select loop orientation so the new faces oppose existing boundary edges.
  const e=E.get(key(start[0],start[1]));check(e?.length===1,"not boundary");
  if(e[0][0]===start[0])start.reverse();
  for(let i=0;i<20;i++){const a=start[i],b=start[(i+1)%20],e=E.get(key(a,b));check(e?.length===1&&e[0][0]===b,"socket orientation")}
  const sections=arm?[[.295,1.36,0,.068,.066],[.31,1.29,0,.059,.059],[.315,1.23,0,.051,.052],[.32,1.18,.003,.055,.052],[.333,1.11,.008,.051,.048],[.345,1.00,.005,.037,.035]]:[[.16,.83,0,.082,.092],[.143,.73,0,.088,.095],[.13,.62,0,.063,.071],[.13,.54,0,.055,.058],[.135,.46,0,.066,.065],[.138,.32,0,.064,.06],[.14,.20,0,.047,.046],[.14,.16,0,.041,.043]];
  let prev=start;
  const centers=[c,...sections.map(q=>[side*q[0],q[1],q[2]])];
  // Use the initial loop's cyclic order and orientation; map onto an ellipse in the local limb plane.
  const tangent=unit(sub(centers[1],centers[0])),u=unit(cross(tangent,[0,0,1])),w=unit(cross(tangent,u));
  const d=sub(V[start[0]],c),phase=Math.atan2(dot(d,w),dot(d,u));
  const d1=sub(V[start[1]],c),phase1=Math.atan2(dot(d1,w),dot(d1,u));
  const sign=Math.atan2(Math.sin(phase1-phase),Math.cos(phase1-phase))>=0?1:-1;
  for(let k=0;k<sections.length;k++){
   const q=sections[k],center=centers[k+1],axis=unit(sub(centers[Math.min(k+2,centers.length-1)],centers[k])),x=unit(cross(axis,[0,0,1])),z=unit(cross(axis,x)),ring=[];
   for(let i=0;i<20;i++){const ang=phase+sign*2*Math.PI*i/20;ring.push(V.length);V.push(center.map((v,j)=>Number((v+x[j]*q[3]*Math.cos(ang)+z[j]*q[4]*Math.sin(ang)).toFixed(7))))}
   for(let i=0;i<20;i++){let j=(i+1)%20;F.push([prev[i],prev[j],ring[j],ring[i]])}prev=ring;
  }
  ports.push({name:arm?"wrist_"+s.name.slice(-1):"ankle_"+s.name.slice(-1),vertices:prev.map(i=>i+1),center:avg(prev)});
 }
 const E=edgeMap(),adj=new Map(),boundary=new Map(),add=(m,a,b)=>{if(!m.has(a))m.set(a,[]);m.get(a).push(b)};
 let min=Infinity;const area=(a,b,c)=>Math.hypot(...cross(sub(b,a),sub(c,a)))/2;
 for(const f of F){check(f.length===4&&new Set(f).size===4,"quad");min=Math.min(min,area(V[f[0]],V[f[1]],V[f[2]]),area(V[f[0]],V[f[2]],V[f[3]]))}
 check(min>1e-10&&V.flat().every(Number.isFinite),"degenerate");
 for(const e of E.values()){check(e.length===1||e.length===2,"edge incidence");const [a,b]=e[0];add(adj,a,b);add(adj,b,a);if(e.length===2)check(e[1][0]===b&&e[1][1]===a,"winding");else{add(boundary,a,b);add(boundary,b,a)}}
 function comps(m){let seen=new Set(),sizes=[];for(const k of m.keys()){if(seen.has(k))continue;let stack=[k],n=0;seen.add(k);while(stack.length){let a=stack.pop();n++;for(const b of m.get(a)||[])if(!seen.has(b)){seen.add(b);stack.push(b)}}sizes.push(n)}return sizes.sort((a,b)=>a-b)}
 check([...boundary.values()].every(x=>x.length===2),"boundary degree");const loops=comps(boundary);check(loops.join(",")==="20,20,20,20,48,48","loops");check(comps(adj).length===1&&adj.size===V.length,"connectivity");check(V.length-E.size+F.length===-4,"euler");check(V.length===1220&&F.length===1136,"counts");
 const output=["# R07.3 connected limb prototype; no fit or intersection claim","o R073_body",...V.map(v=>"v "+v.map(n=>n.toFixed(7)).join(" ")),...F.map(f=>"f "+f.map(i=>i+1).join(" "))].join("\n")+"\n";
 return {obj:output,report:{vertices:V.length,quads:F.length,edges:E.size,addedVertices:V.length-baseV,addedQuads:F.length-baseF,boundaryLoops:loops,euler:-4,connectedComponents:1,minTriangleArea:min,ports,limitations:"parametric limb shell; hands, feet, head, pelvic closure, intersection testing, fit, UV and skinning pending"}};
}
module.exports=build;
if(require.main===module){const fs=require('node:fs');const [obj,report,out]=process.argv.slice(2);if(!obj||!report||!out)throw Error('Usage: node limbs_r073.cjs torso.obj sockets.json output.obj');const r=build(fs.readFileSync(obj,'utf8'),JSON.parse(fs.readFileSync(report,'utf8')));fs.writeFileSync(out,r.obj,{flag:'wx'});console.log(JSON.stringify(r.report,null,2));}
