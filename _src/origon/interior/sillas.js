/* ORIGON · coreografía de sillones (gemelo digital)
   Reglas del gemelo de carriles (oct-2026) aplicadas a la geometría del vagon_render.blend:
   - Base de tracción diferencial guiada por cinta magnética: un carril de circulación por lado (|z| = 1,038 m),
     sillón plegado, sin adelantamientos ni cruces en el pasillo.
   - Entrada: pasillo → giro en el sitio → (extremos: recta hasta R y giro) → boca → bloqueo 0,35 s →
     despliegue 0,7 s → deslizamiento por el carril hasta la plaza → anclaje. Salida: la inversa.
   - Velocidades: pasillo 0,9 m/s, entrada 0,45 m/s, carril 0,25 m/s, giro 135 °/s.
   - Un sillón desplegado en su carril invade la banda del pasillo (sillón plegado de 660 mm de ancho centrado
     en 1 038 → borde interior a 708 mm; respaldo de un sillón arrimado a ~1 000 mm). Por eso el pasillo no se
     puede cruzar por detrás de un carril ocupado: se planifica en pila (LIFO) y, si hace falta, se aparta un
     sillón al almacén y vuelve (se cuenta como maniobra de apartado).
   Coordenadas: three.js, Y arriba, x a lo largo del coche, z = −y de Blender. Lado A: z < 0 (almacén en −x). */
(function(root){
'use strict';
const LANE=1.038, GAP=0.85, PASS=0.72, V_LANE=0.9, V_ENTRY=0.45, V_RAIL=0.25, W_TURN=135*Math.PI/180,
      T_LOCK=0.35, T_FOLD=0.7, DT=0.05, T_TABLES=8, HEX=[-5.086,-2.543,0,2.543,5.086],
      ST_MOUTH={A:-6.2,B:6.2};
// Carriles: bbox en Blender [x0,x1,y0,y1] (EST_carril_*), sin tornillería ni calzos
const RB=[[1.702,1.846,0.365,1.28],[2.523,2.563,0.365,1.28],[3.239,3.383,0.365,1.28],[4.245,4.389,0.365,1.28],[5.066,5.106,0.365,1.28],[5.689,6.041,0.34,0.56],[-5.106,-5.066,-1.28,-0.365],[-6.041,-5.689,-0.56,-0.34],[-4.389,-4.245,-1.28,-0.365],[-3.383,-3.239,-1.28,-0.365],[-2.563,-2.523,-1.28,-0.365],[-1.846,-1.702,-1.28,-0.365],[-0.84,-0.696,-1.28,-0.365],[-0.02,0.02,-1.28,-0.365],[0.696,0.84,-1.28,-0.365],[1.702,1.846,-1.28,-0.365],[2.523,2.563,-1.28,-0.365],[3.239,3.383,-1.28,-0.365],[4.245,4.389,-1.28,-0.365],[5.066,5.106,-1.28,-0.365],[5.689,6.041,-0.56,-0.34],[-5.106,-5.066,0.365,1.28],[-6.041,-5.689,0.34,0.56],[-4.389,-4.245,0.365,1.28],[-3.383,-3.239,0.365,1.28],[-2.563,-2.523,0.365,1.28],[-1.846,-1.702,0.365,1.28],[-0.84,-0.696,0.365,1.28],[-0.02,0.02,0.365,1.28],[0.696,0.84,0.365,1.28]];
const RECT=[-3.8145,-1.2715,1.2715,3.8145], RECT_N=['R1','R2','R3','R4'];
const sgnOf=s=>s==='A'?-1:1;
const wrap=a=>{while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;return a};
const nearestHex=x=>HEX.reduce((b,h)=>Math.abs(h-x)<Math.abs(b-x)?h:b,HEX[0]);
const rails=RB.map((b,i)=>{const [x0,x1,y0,y1]=b,cx=(x0+x1)/2,w=x1-x0,side=(y0+y1)/2>0?'A':'B',sg=sgnOf(side),xh=nearestHex(cx);
  const fx=Math.sign(xh-cx)*0.866,f={x:fx,z:-sg*0.5},thc=sg<0?0:Math.PI;  // f: hacia la mesa por la cara inclinada
  const r={id:i,side,sg,cx,x0,x1,a0:Math.min(Math.abs(y0),Math.abs(y1)),a1:Math.max(Math.abs(y0),Math.abs(y1)),thc,f,thf:Math.atan2(f.x,f.z)};
  if(w<0.06){r.kind='S';r.ax=cx}
  else if(r.a1-r.a0>0.6){r.kind='J';r.ax=(Math.abs(x0-xh)>Math.abs(x1-xh)?x0+0.02:x1-0.02);
    const rx=RECT.findIndex(c=>Math.abs(c-r.ax)<0.93);r.rect=rx>=0?RECT_N[rx]:null}
  else{r.kind='E';const ox=Math.abs(x0-xh)>Math.abs(x1-xh)?x0:x1,oz=sg*r.a1;r.Mout={x:ox+0.02*f.x,z:oz+0.02*f.z};r.R={x:r.Mout.x-0.08*f.x,z:r.Mout.z-0.08*f.z};r.ax=r.R.x}
  r.laneX=r.ax;return r});
function railOf(x,z){const side=z<0?'A':'B',a=Math.abs(z);let best=null,bd=1e9;
  for(const r of rails){if(r.side!==side)continue;if(x<r.x0-0.05||x>r.x1+0.05||a<r.a0-0.05||a>r.a1+0.05)continue;const d=Math.abs(x-r.cx);if(d<bd){bd=d;best=r}}return best}
// recorrido por el carril desde la boca hasta la plaza: [{x,z,th,b}] (b: el rumbo se reparte a lo largo del tramo)
function railPath(r,seat){
  if(r.kind==='E')return [{x:r.Mout.x,z:r.Mout.z,th:r.thf},{x:seat.x,z:seat.z,th:seat.th,b:true}];
  const M={x:r.ax,z:r.sg*LANE,th:r.thc};
  if(r.kind==='J'&&Math.abs(seat.x-r.ax)>0.04){const t=(seat.x-r.ax)/r.f.x,B={x:r.ax,z:seat.z-t*r.f.z};
    return [M,{x:r.ax,z:B.z+r.sg*0.24,th:r.thc},{x:B.x,z:B.z,th:r.thf,b:true},{x:seat.x,z:seat.z,th:seat.th,b:true}]}
  return [M,{x:seat.x,z:seat.z,th:seat.th,b:true}]}
const revPath=P=>P.map((_,k)=>{const q=P[P.length-1-k];return {x:q.x,z:q.z,th:q.th,b:k>0?!!P[P.length-k].b:false}});
const inclined=(r,seat)=>r.kind==='E'||(r.kind==='J'&&Math.abs(seat.x-r.ax)>0.04);
const yawOf=m=>Math.atan2(-m[5],-m[7]);   // m = [vis, 16 col-major]; frente = −Y local de Blender
function readState(E,k){const seats=[],stored=[];
  for(let id=1;id<=20;id++){const m=E.states[k]['SV4_'+id+'_cubierta_base'];if(!m)continue;
    if(m[0]){const seat={x:m[13],z:m[15],th:yawOf(m)};seats.push({id,seat,rail:railOf(seat.x,seat.z)})}else stored.push(id)}
  const alm={A:[],B:[]};Object.keys(E.states[k]).forEach(n=>{const mm=n.match(/^ALM([AB])_silla_(\d+)$/);if(mm){const v=E.states[k][n];alm[mm[1]].push({n,x:v[13],z:v[15],th:yawOf(v),vis:!!v[0]})}});
  alm.A.sort((a,b)=>a.x-b.x);alm.B.sort((a,b)=>b.x-a.x);   // del fondo del almacén hacia la boca
  return {seats,stored,alm}}

// ---------- plan (greedy LIFO por lado)
function planSide(side,cur,nxt,nTot){
  const R=rails.filter(r=>r.side===side).sort((a,b)=>(a.laneX-b.laneX)*(side==='A'?1:-1));
  const idx=new Map(R.map((r,i)=>[r.id,i+1]));const K=R.length;
  let s0=0,s1=0;cur.forEach(s=>{s0|=1<<(idx.get(s.rail.id)-1)});nxt.forEach(s=>{s1|=1<<(idx.get(s.rail.id)-1)});
  const pc=m=>{let c=0;while(m){m&=m-1;c++}return c};
  const xs=[side==='A'?-8.4:8.4,...R.map(r=>r.laneX)];   // posición en pasillo (0 = almacén)
  const SLOTS=10,stored=m=>nTot-pc(m);
  // Dijkstra: coste = 1000 por movimiento + metros de pasillo
  const dist=new Map([[s0,0]]),prev=new Map(),heap=[[0,s0]],done=new Set();
  const push=(c,m)=>{heap.push([c,m]);let i=heap.length-1;while(i>0){const p=(i-1)>>1;if(heap[p][0]<=heap[i][0])break;[heap[p],heap[i]]=[heap[i],heap[p]];i=p}};
  const pop=()=>{const top=heap[0],last=heap.pop();if(heap.length){heap[0]=last;let i=0;for(;;){const l=2*i+1,r=l+1;let m=i;if(l<heap.length&&heap[l][0]<heap[m][0])m=l;if(r<heap.length&&heap[r][0]<heap[m][0])m=r;if(m===i)break;[heap[m],heap[i]]=[heap[i],heap[m]];i=m}}return top};
  heap.length=0;push(0,s0);
  while(heap.length){const [c,m]=pop();if(done.has(m))continue;done.add(m);if(m===s1)break;
    const occ=i=>(m>>(i-1))&1;const relax=(nm,from,to)=>{const nc=c+1000+Math.abs(xs[from]-xs[to]);if(nc<(dist.get(nm)??1e18)){dist.set(nm,nc);prev.set(nm,[m,from,to]);push(nc,nm)}};
    let firstOcc=K+1;for(let i=1;i<=K;i++)if(occ(i)){firstOcc=i;break}
    if(stored(m)>0)for(let j=1;j<firstOcc;j++)relax(m|(1<<(j-1)),0,j);
    for(let i=1;i<=K;i++){if(!occ(i))continue;let lo=0,hi=K+1;for(let k=i-1;k>=1;k--)if(occ(k)){lo=k;break}for(let k=i+1;k<=K;k++)if(occ(k)){hi=k;break}
      const base=m&~(1<<(i-1));for(let j=lo+1;j<hi;j++)if(j!==i)relax(base|(1<<(j-1)),i,j);
      if(lo===0&&stored(m)<SLOTS)relax(base,i,0)}}
  const moves=[];let m=s1;if(!dist.has(s1))return {R,idx,moves,temp:0,fail:true};
  while(m!==s0){const [pm,from,to]=prev.get(m);moves.unshift({from,to});m=pm}
  // apartados: carril que se vacía y vuelve a llenarse
  let temp=0;moves.forEach((mv,k)=>{if(mv.from&&((s1>>(mv.from-1))&1))temp++});
  return {R,idx,moves,temp}}

function plan(E,curK,nxtK,hCur,hNxt){
  const C=readState(E,curK),N=readState(E,nxtK);
  const out={sides:{},laneMoves:0,temp:0,slides:0};
  for(const side of ['A','B']){const cs=C.seats.filter(s=>s.rail&&s.rail.side===side),ns=N.seats.filter(s=>s.rail&&s.rail.side===side);
    const nTot=cs.length+C.alm[side].filter(q=>q.vis).length;const p=planSide(side,cs,ns,nTot);out.sides[side]={...p,cs,ns};out.laneMoves+=p.moves.length;out.temp+=p.temp;
    ns.forEach(t=>{const c=cs.find(s=>s.rail.id===t.rail.id);if(c&&!p.moves.some(m=>m.from===p.idx.get(t.rail.id)))if(Math.hypot(c.seat.x-t.seat.x,c.seat.z-t.seat.z)>0.02||Math.abs(wrap(c.seat.th-t.seat.th))>0.05)out.slides++})}
  out.C=C;out.N=N;return out}

// ---------- simulación
function simulate(E,curK,nxtK,hCur,hNxt){
  const P=plan(E,curK,nxtK,hCur,hNxt),C=P.C,N=P.N;
  const rising=new Set(RECT_N.filter(n=>!(hCur[n]>0)&&hNxt[n]>0)),lowering=new Set(RECT_N.filter(n=>hCur[n]>0&&!(hNxt[n]>0)));
  const tablesChange=Object.keys(hNxt).some(n=>hNxt[n]!==hCur[n]);
  const ag=new Map();
  const mk=(id,side)=>({id,side,x:0,z:0,th:0,u:0,led:0,inLane:false,parked:false,tasks:[],blk:0,dist:0,rail:null});
  // estado inicial
  C.seats.forEach(s=>{if(!s.rail)return;const a=mk(s.id,s.rail.side);Object.assign(a,{x:s.seat.x,z:s.seat.z,th:s.seat.th,rail:s.rail,seat:s.seat});ag.set(s.id,a)});
  const storedIds=C.stored.slice(),slots={A:C.alm.A.map(s=>({...s,ag:null})),B:C.alm.B.map(s=>({...s,ag:null}))};
  for(const side of ['A','B'])slots[side].forEach(sl=>{if(sl.vis&&storedIds.length){const a=mk(storedIds.shift(),side);Object.assign(a,{x:sl.x,z:sl.z,th:sl.th,u:1,led:2,parked:true,slot:sl});sl.ag=a;ag.set(a.id,a)}});
  storedIds.forEach(id=>{const a=mk(id,'A');a.ghost=true;a.u=1;a.led=2;a.parked=true;ag.set(id,a)}); // sin hueco (no debería ocurrir)
  const railOcc=new Map();ag.forEach(a=>{if(a.rail)railOcc.set(a.rail.id,a)});
  const all=[...ag.values()];
  // tareas
  const tq=(a,t)=>a.tasks.push(t);
  function exitTasks(a,r,seat){const path=revPath(railPath(r,seat));
    tq(a,{t:'wait',d:T_LOCK,led:1});
    if(r.kind!=='E')tq(a,{t:'reserve',x:r.laneX});
    tq(a,{t:'path',P:path,v:V_RAIL});
    tq(a,{t:'fold'});tq(a,{t:'wait',d:T_LOCK});tq(a,{t:'free',rail:r});
    if(r.kind==='E'){tq(a,{t:'drive',to:r.R,v:V_ENTRY,rev:true});tq(a,{t:'reserve',x:r.laneX});tq(a,{t:'turn',th:wrap(r.thc+Math.PI)});tq(a,{t:'drive',to:{x:r.R.x,z:r.sg*LANE},v:V_ENTRY})}}
  function enterTasks(a,r,seat,waitT){
    tq(a,{t:'lane',x:r.laneX,face:true});
    tq(a,{t:'turn',th:r.thc});
    if(r.kind==='E'){tq(a,{t:'drive',to:r.R,v:V_ENTRY,leave:true});tq(a,{t:'turn',th:r.thf});tq(a,{t:'drive',to:r.Mout,v:V_ENTRY})}
    tq(a,{t:'wait',d:T_LOCK});tq(a,{t:'take',rail:r});tq(a,{t:'unfold'});
    if(waitT)tq(a,{t:'tables'});
    tq(a,{t:'path',P:railPath(r,seat),v:V_RAIL});tq(a,{t:'wait',d:T_LOCK,led:0,done:true});}
  // movimientos con dependencias
  const M=[];
  for(const side of ['A','B']){const S=P.sides[side];
    S.moves.forEach((m,k)=>{const rf=m.from?S.R[m.from-1]:null,rt=m.to?S.R[m.to-1]:null;
      const fx=rf?rf.laneX:ST_MOUTH[side],tx=rt?rt.laneX:ST_MOUTH[side];
      const ex=x=>x===ST_MOUTH[side]?(side==='A'?-10.2:10.2):x;
      M.push({side,k,m,rf,rt,fx,tx,dir:Math.sign(tx-fx)||1,lo:Math.min(ex(fx),ex(tx)),hi:Math.max(ex(fx),ex(tx)),deps:[],state:'wait'})})}
  M.forEach((mk2,i)=>{M.forEach((mj,j)=>{if(j>=i||mj.side!==mk2.side)return;
    const ov=mj.hi+GAP>mk2.lo&&mk2.hi+GAP>mj.lo;
    const sameRail=(mk2.m.from&&mk2.m.from===mj.m.to)||(mk2.m.to&&mk2.m.to===mj.m.from);
    let convoy=false;
    if(mj.dir===mk2.dir){const d=mk2.dir,sk=(mk2.fx-mj.fx)*d,te=m=>m.rt?m.tx:(m.side==='A'?-10.2:10.2);let dk=(te(mk2)-te(mj))*d;
      if(!mk2.rt&&!mj.rt)dk=sk<=0.01?-1:1;
      convoy=(sk<=0.01&&dk<-0.3)||(sk>=-0.01&&dk>0.3)}
    if(sameRail||(ov&&!convoy))mk2.deps.push(mj);else if(convoy)(mk2.ldeps=mk2.ldeps||[]).push(mj)})});
  // asientos destino por raíl
  const tgt=new Map();N.seats.forEach(s=>{if(s.rail)tgt.set(s.rail.id,s.seat)});
  const needWait=(r,seat)=>tablesChange&&r.kind==='J'&&inclined(r,seat)&&r.rect&&lowering.has(r.rect);
  // deslizamientos de los que se quedan
  const tableBlockers=[];
  ag.forEach(a=>{if(!a.rail)return;const r=a.rail,stays=tgt.has(r.id)&&!P.sides[a.side].moves.some(m=>m.from===P.sides[a.side].idx.get(r.id));
    if(r.kind==='J'&&inclined(r,a.seat)&&r.rect&&rising.has(r.rect))tableBlockers.push(a);
    if(stays){const t=tgt.get(r.id);if(Math.hypot(a.seat.x-t.x,a.seat.z-t.z)>0.02||Math.abs(wrap(a.seat.th-t.th))>0.05){
      const path=[...revPath(railPath(r,a.seat)).slice(0,-1),...railPath(r,t).slice(1)];
      if(needWait(r,t))tq(a,{t:'tables'});
      tq(a,{t:'wait',d:T_LOCK,led:1});tq(a,{t:'path',P:path,v:V_RAIL,onRail:true});tq(a,{t:'wait',d:T_LOCK,led:0,done:true});a.seat=t}}});
  // estado de simulación
  let t=0,forced=0,lastProg=0,tablesStart=tablesChange&&!tableBlockers.length?0:null,laneM=0;
  const tablesDone=()=>tablesStart!==null&&t>=tablesStart+T_TABLES;
  const frames=[],ids=all.map(a=>a.id);
  const laneAgents=side=>all.filter(a=>a.side===side&&a.inLane);
  function launch(mv){const S=P.sides[mv.side];let a;
    if(mv.rf){a=railOcc.get(mv.rf.id);if(!a)return false;exitTasks(a,mv.rf,a.seat)}
    else{const sl=slots[mv.side].filter(s=>s.ag&&!s.out);if(!sl.length)return false;const s=sl[sl.length-1];a=s.ag;s.out=true;
      // salir del almacén: marcha atrás hasta la boca, giro de 180° y al pasillo
      tq(a,{t:'reserve',x:a.x,x2:ST_MOUTH[mv.side]+(mv.side==='A'?0.1:-0.1),store:true});tq(a,{t:'unpark',slot:s});tq(a,{t:'drive',to:{x:ST_MOUTH[mv.side]+(mv.side==='A'?0.1:-0.1),z:a.z},v:V_ENTRY,rev:true});tq(a,{t:'turn',th:wrap(a.th+Math.PI)})}
    if(mv.rt){const seat=tgt.get(mv.rt.id);enterTasks(a,mv.rt,seat,needWait(mv.rt,seat));a.dest=mv.rt}
    else{tq(a,{t:'lane',x:'slot'});a.dest=null}
    tq(a,{t:"mvdone",mv});a.src=mv.rf;a.laneDone=false;mv.ag=a;mv.state='run';return true}
  function laneLimit(a,dir){let lim=1e9;
    for(const o of laneAgents(a.side)){if(o===a)continue;const d=(o.x-a.x)*dir;if(d>-0.01)lim=Math.min(lim,Math.max(0,d-GAP))}
    railOcc.forEach((o,rid)=>{const r=rails[rid];if(r.side!==a.side||o===a||r===a.dest||r===a.src)return;const d=(r.laneX-a.x)*dir;if(d>-0.01)lim=Math.min(lim,Math.max(0,d-PASS))});
    return lim}
  function stepAgent(a){const T=a.tasks[0];if(!T)return false;
    const turnTo=th=>{const d=wrap(th-a.th),s=W_TURN*DT;if(Math.abs(d)<=s){a.th=th;return true}a.th=wrap(a.th+Math.sign(d)*s);return false};
    const moveTo=(p,v,rev)=>{const dx=p.x-a.x,dz=p.z-a.z,d=Math.hypot(dx,dz),s=v*DT;if(d<=s){a.x=p.x;a.z=p.z;a.dist+=d;return true}a.x+=dx/d*s;a.z+=dz/d*s;a.dist+=s;return false};
    switch(T.t){
    case 'wait':if(T.led!==undefined)a.led=T.led;T.e=(T.e||0)+DT;if(T.e>=T.d){a.tasks.shift();if(T.done)a.fin=true}return true;
    case 'fold':a.u=Math.min(1,a.u+DT/T_FOLD);if(a.u>=1)a.tasks.shift();return true;
    case 'unfold':a.u=Math.max(0,a.u-DT/T_FOLD);if(a.u<=0)a.tasks.shift();return true;
    case 'free':railOcc.delete(T.rail.id);a.rail=null;a.tasks.shift();return true;
    case 'take':railOcc.set(T.rail.id,a);a.rail=T.rail;a.inLane=false;a.laneDone=true;a.tasks.shift();return true;
    case 'unpark':T.slot.ag=null;T.slot.out=false;a.parked=false;a.led=1;a.tasks.shift();return true;
    case 'tables':if(tablesDone()){a.tasks.shift();return true}return false;
    case 'mvdone':T.mv.state='done';a.tasks.shift();return true;
    case 'reserve':{if(a.inLane){a.tasks.shift();return true}
      const lo=Math.min(T.x,T.x2??T.x)-GAP,hi=Math.max(T.x,T.x2??T.x)+GAP;let busy=laneAgents(a.side).some(o=>o!==a&&o.x>lo&&o.x<hi);
      if(T.store){const L=slots[a.side],i=L.findIndex(q=>q.ag===a);if(L.slice(i+1).some(q=>q.ag))busy=true}if(busy)return false;a.inLane=true;a.tasks.shift();return true}
    case 'turn':if(turnTo(T.th))a.tasks.shift();return true;
    case 'drive':{const tgtP=T.to;if(!T.rev){const h=Math.atan2(tgtP.x-a.x,tgtP.z-a.z);if(Math.hypot(tgtP.x-a.x,tgtP.z-a.z)>0.005&&Math.abs(wrap(h-a.th))>0.01){turnTo(h);return true}}
      if(moveTo(tgtP,T.v)){a.tasks.shift();if(T.leave)a.inLane=false}return true}
    case 'path':{const i=T.i||0,p=T.P[i];if(!p){a.tasks.shift();return true}
      if(T.si!==i){T.si=i;T.s={x:a.x,z:a.z,th:a.th,d:Math.hypot(p.x-a.x,p.z-a.z)}}
      if(p.b&&T.s.d>0.01){const okP=moveTo(p,T.v),f=1-Math.hypot(p.x-a.x,p.z-a.z)/T.s.d;a.th=wrap(T.s.th+wrap(p.th-T.s.th)*f);if(okP){a.th=p.th;T.i=i+1}return true}
      const okT=Math.abs(wrap(p.th-a.th))<0.002||turnTo(p.th);const okP=moveTo(p,T.v);if(okT&&okP){a.th=p.th;T.i=i+1}return true}
    case 'lane':{if(!a.inLane)a.inLane=true;let tx=T.x;
      if(tx==='slot'){if(!T.slot){const fr=slots[a.side].filter(s=>!s.ag);T.slot=fr[0];T.slot.ag=a;T.slot.res=true}tx=T.slot.x}
      const dir=Math.sign(tx-a.x);if(Math.abs(tx-a.x)<0.002){a.x=tx;
        if(T.slot){if(turnTo(T.slot.th)){a.parked=true;a.inLane=false;a.led=2;a.slot=T.slot;a.laneDone=true;a.tasks.shift()}return true}
        a.tasks.shift();return true}
      const h=dir>0?Math.PI/2:-Math.PI/2;if(Math.abs(wrap(h-a.th))>0.01){turnTo(h);return true}
      let lim=T.slot?Math.min(Math.abs(tx-a.x),laneLimitSlot(a,dir)):Math.min(Math.abs(tx-a.x),laneLimit(a,dir));
      if(a.force>0){lim=Math.abs(tx-a.x);a.force-=DT}
      const s=Math.min(V_LANE*DT,lim);if(s<=1e-6)return false;a.x+=dir*s;a.dist+=s;laneM+=s;return true}}
    return false}
  function laneLimitSlot(a,dir){let lim=1e9;for(const o of laneAgents(a.side)){if(o===a)continue;const d=(o.x-a.x)*dir;if(d>-0.01)lim=Math.min(lim,Math.max(0,d-GAP))}return lim}
  const rec=()=>{const f=new Float32Array(all.length*6);all.forEach((a,i)=>{f.set([a.x,a.z,a.th,a.u,a.led,a.parked?1:0],i*6)});frames.push(f)};
  rec();
  while(t<600){
    // lanzar movimientos
    for(const mv of M)if(mv.state==='wait'&&mv.deps.every(d=>d.state==='done'||(d.ag&&d.ag.laneDone))&&(mv.ldeps||[]).every(d=>d.state==='done'||(d.ag&&(d.ag.inLane||d.ag.laneDone)&&!d.ag.rail)))launch(mv);
    if(tablesStart===null&&tablesChange&&tableBlockers.every(a=>a.fin||Math.hypot(a.x-a._sx,a.z-a._sz)>0.25))tablesStart=t;
    let prog=false;for(const a of all){if(a._sx===undefined){a._sx=a.x;a._sz=a.z}if(stepAgent(a))prog=true}
    t+=DT;rec();
    const busy=M.some(m=>m.state!=='done')||all.some(a=>a.tasks.length)||(tablesChange&&!tablesDone());
    if(!busy)break;
    if(prog)lastProg=t;else if(t-lastProg>6){if(root.DEBUG_SIM)console.log('OCC',[...railOcc.keys()].map(k=>rails[k].side+rails[k].laneX.toFixed(2)).join(' '),'MOVES',M.filter(m=>m.side==='A').map(m=>m.fx.toFixed(2)+'>'+m.tx.toFixed(2)+':'+m.state[0]+(m.deps.length?'('+m.deps.map(d=>M.indexOf(d)).join(',')+')':'')).join(' '));if(root.DEBUG_SIM)console.log('STUCK t',t.toFixed(1),all.filter(a=>a.tasks.length).map(a=>a.id+':'+a.side+':'+a.x.toFixed(2)+','+a.z.toFixed(2)+':'+(a.inLane?'L':'')+':'+a.tasks.slice(0,2).map(q=>q.t+(q.x!==undefined?'@'+(typeof q.x==='number'?q.x.toFixed(2):q.x):'')).join('>')).join(' | '));const b=all.find(a=>a.tasks[0]&&a.tasks[0].t==='lane');if(b){b.force=1.5;forced++;lastProg=t}else break}}
  return {ids,frames,dt:DT,tTotal:t,tables:tablesChange?{start:tablesStart??0,dur:T_TABLES}:null,
    stats:{laneMoves:P.laneMoves,temp:P.temp,slides:P.slides,forced,laneM:Math.round(laneM)},
    final:all.map(a=>({id:a.id,x:a.x,z:a.z,parked:a.parked}))}}

root.ORIGON_SILLAS={rails,plan,simulate,railOf,LANE,readState};
})(typeof window!=='undefined'?window:globalThis);
