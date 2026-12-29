const THREE=Object.assign({},require("three"));THREE.OrbitControls=require("three/examples/jsm/controls/OrbitControls.js").OrbitControls;
module.exports=function(host,G,D){
document.documentElement.dataset.theme="dark";
const style=document.createElement("style");style.textContent="\n:root{color-scheme:light;--bg:#dfe7ee;--panel:#ffffffee;--ink:#14263b;--mute:#51647a;--line:#c3d0dc;--ground:#c5d2de;--drain:#e2553f;--fill:#0f9d8a;--even:#6f87a6;--mark:#e8a200;--land:#f7f9fb;--bld:#aebccb;--bike:#14263b}\n@media(prefers-color-scheme:dark){:root:not([data-theme=light]){color-scheme:dark;--bg:#091322;--panel:#17283fee;--ink:#eaf1f8;--mute:#9db0c6;--line:#2c4260;--ground:#294363;--drain:#ff7a62;--fill:#35cfb6;--even:#7d97bb;--mark:#ffc533;--land:#1f3857;--bld:#5b7aa3;--bike:#fff1b8}}\n:root[data-theme=dark]{color-scheme:dark;--bg:#091322;--panel:#17283fee;--ink:#eaf1f8;--mute:#9db0c6;--line:#2c4260;--ground:#294363;--drain:#ff7a62;--fill:#35cfb6;--even:#7d97bb;--mark:#ffc533;--land:#1f3857;--bld:#5b7aa3;--bike:#fff1b8}\nhtml,body{height:100%;margin:0;overflow:hidden}\n.dcr{height:100%;width:100%;background:var(--bg);color:var(--ink);font:15px/1.35 Barlow,Segoe UI,sans-serif;display:flex;flex-direction:column}\nheader,footer{display:flex;flex-wrap:wrap;gap:8px 18px;align-items:center;padding:10px 14px}\nh1,.big{font:600 28px/1 \"Barlow Condensed\",sans-serif;margin:0}\nh2{font-size:18px;margin:0 0 4px}\nmain{flex:1;position:relative;min-height:260px}\ncanvas{display:block;touch-action:none}\naside{position:absolute;right:10px;top:8px;width:270px;max-height:calc(100% - 16px);overflow:auto;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px;box-sizing:border-box}\n@media(max-width:640px){aside{left:8px;right:8px;width:auto;top:auto;bottom:8px;max-height:38%}}\nbutton,select{font:inherit;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:5px 11px;cursor:pointer}\naside li button{width:100%;text-align:left;margin-top:4px}\nul{list-style:none;padding:0;margin:0 0 10px}\ninput[type=range]{flex:1;min-width:160px;accent-color:var(--mark)}\n.m{color:var(--mute)}.k{display:inline-block;width:10px;height:10px;margin-right:5px}\n#labels{position:absolute;inset:0;overflow:hidden;pointer-events:none}\n.lb{position:absolute;left:0;top:0;pointer-events:auto;white-space:nowrap;font-size:13px;padding:2px 8px}\n.lb.area{background:none;border:0;pointer-events:none;font:600 20px \"Barlow Condensed\",sans-serif;color:var(--mute)}\n#tip{position:absolute;left:8px;top:8px;max-width:280px;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:8px 12px}\n#tip:empty{display:none}\n#mini{position:absolute;left:8px;bottom:8px;background:var(--panel);border:1px solid var(--line);border-radius:10px;cursor:pointer}\n@media(max-width:640px){#mini{display:none}}\ninput#find{font:inherit;color:var(--ink);background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:5px 10px;width:230px;max-width:100%}\n";document.head.appendChild(style);
const root=document.createElement("div");root.className="dcr";root.innerHTML="<header><h1>Dock Control Room</h1><span id=\"day\" class=\"m\"></span><span id=\"kpi\"></span></header>\n<main id=\"view\"><div id=\"labels\"></div><div id=\"tip\" aria-live=\"polite\"></div><canvas id=\"mini\" width=\"120\" height=\"210\" aria-label=\"Mini-map, north is up. Click to move there.\"></canvas><aside id=\"side\" aria-live=\"polite\"></aside></main>\n<footer>\n<input id=\"find\" list=\"names\" placeholder=\"Find a place or station\" aria-label=\"Find a place or station\"><datalist id=\"names\"></datalist><button id=\"tour\">Show me around</button><button id=\"play\">Play day</button><input id=\"hr\" type=\"range\" min=\"0\" max=\"23\" value=\"8\" aria-label=\"Hour of day\"><span id=\"clock\" class=\"big\"></span>\n<select id=\"mode\" aria-label=\"Colour by\"><option value=\"a\">Actual flow</option><option value=\"p\">Forecast flow</option></select>\n<select id=\"type\" aria-label=\"Station type\"></select>\n<select id=\"cam\" aria-label=\"Camera\"></select>\n<span><i class=\"k\" style=\"background:var(--drain)\"></i>Losing bikes <i class=\"k\" style=\"background:var(--fill)\"></i>Gaining <i class=\"k\" style=\"background:var(--even)\"></i>About even. Height is rides in the hour. Bikes follow the busiest routes in straight lines, as a sample.</span>\n</footer>\n";host.appendChild(root);
const S=D.stations,N=S.length,$=id=>document.getElementById(id);
const css=n=>new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--'+n).trim().slice(0,7));
const X=g=>(g+73.96)*84.2,Z=a=>-(a-40.745)*111;
$('day').textContent=new Date(D.day+'T12:00').toLocaleDateString('en-GB',{weekday:'long',day:'numeric',month:'long',year:'numeric'});
$('type').innerHTML='<option value="">All station types</option>'+[...new Set(S.map(s=>s.type).filter(Boolean))].sort().map(t=>`<option>${t}</option>`).join('');
const view=$('view'),R=new THREE.WebGLRenderer({antialias:true});R.setPixelRatio(Math.min(devicePixelRatio,2));view.prepend(R.domElement);
const scene=new THREE.Scene(),cam=new THREE.PerspectiveCamera(42,1,.05,300),ctl=new THREE.OrbitControls(cam,R.domElement);
ctl.enableDamping=true;ctl.maxPolarAngle=1.45;ctl.minDistance=.12;ctl.maxDistance=90;
const sun=new THREE.DirectionalLight(0xffffff,.65);sun.position.set(8,20,6);scene.add(sun,new THREE.AmbientLight(0xffffff,.55));
const box=new THREE.BoxGeometry(1,1,1);box.translate(0,.5,0);
const towers=new THREE.InstancedMesh(box,new THREE.MeshLambertMaterial(),N);
const pads=new THREE.InstancedMesh(new THREE.CircleGeometry(.16,12).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial(),N);
towers.frustumCulled=false;const o=new THREE.Object3D();
S.forEach((s,i)=>{o.position.set(X(s.lng),-.01,Z(s.lat));o.updateMatrix();pads.setMatrixAt(i,o.matrix);towers.setColorAt(i,new THREE.Color())});
scene.add(towers);
const shape=r=>new THREE.Shape(r.map(p=>new THREE.Vector2(X(p[0]),-Z(p[1]))));
const landMat=new THREE.MeshBasicMaterial(),bldMat=new THREE.MeshLambertMaterial({transparent:true,opacity:.6}),bikeMat=new THREE.MeshBasicMaterial(),lineMat=new THREE.LineBasicMaterial({transparent:true,opacity:.35});
const land=new THREE.Mesh(new THREE.ShapeGeometry(G.coast.map(shape)).rotateX(-Math.PI/2),landMat);land.position.y=-.012;scene.add(land);
{const all=[];G.buildings.forEach(([h,r])=>{if(r.length<4)return;const g=new THREE.ExtrudeGeometry(shape(r),{depth:h/1000,bevelEnabled:false});g.rotateX(-Math.PI/2);for(const v of g.attributes.position.array)all.push(v);g.dispose()});
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(all,3));g.computeVertexNormals();const c=[];for(let i=1;i<all.length;i+=3){const v=.7+Math.min(.7,all[i]*3.5);c.push(v,v,v)}g.setAttribute('color',new THREE.Float32BufferAttribute(c,3));bldMat.vertexColors=true;scene.add(new THREE.Mesh(g,bldMat))}
const shoreMat=new THREE.LineBasicMaterial({transparent:true,opacity:.8});
{const p=[];G.coast.forEach(r=>r.forEach((a,i)=>{const b=r[(i+1)%r.length];p.push(X(a[0]),-.006,Z(a[1]),X(b[0]),-.006,Z(b[1]))}));
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));scene.add(new THREE.LineSegments(g,shoreMat))}
scene.fog=new THREE.Fog(0,20,90);
function bikeShape(){const parts=[];const add=(g,x,y,rz=0)=>{g.rotateZ(rz);g.translate(x,y,0);parts.push(g.index?g.toNonIndexed():g)};
 add(new THREE.TorusGeometry(.3,.07,6,14),-.45,.3);add(new THREE.TorusGeometry(.3,.07,6,14),.45,.3);
 add(new THREE.BoxGeometry(.9,.09,.09),0,.45);add(new THREE.BoxGeometry(.6,.09,.09),-.22,.55,1);add(new THREE.BoxGeometry(.6,.09,.09),.3,.55,-1.1);add(new THREE.BoxGeometry(.3,.1,.14),-.18,.85);
 const a=[];parts.forEach(g=>{for(const v of g.attributes.position.array)a.push(v)});const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(a,3));return g}
const B=500,bikes=new THREE.InstancedMesh(bikeShape(),bikeMat,B);bikes.frustumCulled=false;scene.add(bikes);
const at=new Map(S.map(s=>[s.id,s]));let trips=[];const lines=new THREE.LineSegments(new THREE.BufferGeometry(),lineMat);scene.add(lines);
function routes(){const pool=[],pts=[];const type=$('type').value;
 G.flows[hour].forEach(([a,b,n],k)=>{const s=at.get(a),e=at.get(b);if(!s||!e||(type&&s.type!=type))return;if(sel>=0&&S[sel].id!=a&&S[sel].id!=b)return;
  const r=[X(s.lng),Z(s.lat),X(e.lng),Z(e.lat)];for(let i=0;i<n;i++)pool.push(r);if(k<80||sel>=0)pts.push(r[0],.006,r[1],r[2],.006,r[3])});
 trips=Array.from({length:Math.min(B,pool.length)},(_,i)=>pool[Math.floor(i*pool.length/Math.min(B,pool.length))]);
 lines.geometry.dispose();lines.geometry=new THREE.BufferGeometry();lines.geometry.setAttribute('position',new THREE.Float32BufferAttribute(pts,3))}
const dock=new THREE.Group();scene.add(dock);
let hour=8,sel=-1,playing=false,last=0;const H=new Float32Array(N),T=new Float32Array(N);
const net=s=>$('mode').value=='p'?s.pred[hour]:s.arr[hour]-s.dep[hour];
const shown=s=>!$('type').value||s.type==$('type').value;
function paint(){
 const C={d:css('drain'),f:css('fill'),e:css('even'),m:css('mark')};scene.background=css('bg');scene.fog.color=css('bg');shoreMat.color=css('fill');landMat.color=css('land');bldMat.color=css('bld');bikeMat.color=css('bike');lineMat.color=css('mark');routes();
 S.forEach((s,i)=>{const tot=s.dep[hour]+s.arr[hour],n=net(s),r=n==null?0:n/Math.max(tot,4);
  T[i]=!shown(s)?0:sel<0?.03+tot*.015:i==sel?.06+tot*.003:.006;towers.setColorAt(i,i==sel?C.m:r<-.2?C.d:r>.2?C.f:C.e)});
 towers.instanceColor.needsUpdate=true;
 $('clock').textContent=String(hour).padStart(2,'0')+':00';$('hr').value=hour;
 const v=S.filter(shown);
 $('kpi').textContent=`${v.reduce((a,s)=>a+s.dep[hour],0).toLocaleString('en')} rides started this hour from ${v.length.toLocaleString('en')} stations`;
 panel();
}
function panel(){
 const el=$('side');
 if(sel<0){const top=S.map((s,i)=>[s.arr[hour]-s.dep[hour],i]).filter(a=>a[0]<0&&shown(S[a[1]])).sort((a,b)=>a[0]-b[0]).slice(0,5);
  el.innerHTML='<h2>Losing bikes fastest</h2><ul>'+(top.map(([n,i])=>`<li><button data-i="${i}">${S[i].name}: ${-n} net out<br><span class="m">${near(S[i])}</span></button></li>`).join('')||'<li class="m">None this hour.</li>')+'</ul><span class="m">Click a tower or a name. Drag to rotate, scroll to zoom, right-drag to move.</span>';return}
 const s=S[sel],m=Math.max(1,...s.dep,...s.arr),line=a=>a.map((v,h)=>`${h*10},${70-v/m*66}`).join(' ');
 el.innerHTML=`<button data-i="-1">Back</button><h2></h2><div>${near(s)}</div><div class="m">${s.type||'No type'}${s.cap?', '+s.cap+' docks':''}</div>
 <p>${s.dep[hour]} rides out, ${s.arr[hour]} in.<br>Net change ${s.arr[hour]-s.dep[hour]}, forecast ${s.pred[hour]==null?'not available':s.pred[hour].toFixed(1)}.</p>
 <svg viewBox="0 0 230 74" width="100%" role="img" aria-label="Rides out and in by hour"><polyline fill="none" stroke="var(--drain)" stroke-width="2" points="${line(s.dep)}"/><polyline fill="none" stroke="var(--fill)" stroke-width="2" points="${line(s.arr)}"/><path d="M${hour*10} 0V74" stroke="var(--mark)"/></svg>
 <div class="m">Red out, green in. Peak ${m} per hour.</div>
 <p>${s.now?`Latest snapshot: ${s.now.bikes} bikes, ${s.now.docks} free docks.<br><span class="m">The ring shows this, not ${$('clock').textContent}.</span>`:'No snapshot for this station.'}</p>`;
 el.querySelector('h2').textContent=s.name;
}
function select(i){
 sel=i;dock.clear();
 if(i>=0){const s=S[i],x=X(s.lng),z=Z(s.lat),r=Math.max(.07,(s.now?s.now.bikes+s.now.docks:s.cap||30)*.0024);
  if(s.now){const n=s.now.bikes+s.now.docks;
   for(let k=0;k<n;k++){const a=k/n*Math.PI*2,full=k<s.now.bikes;
    const b=new THREE.Mesh(box,new THREE.MeshLambertMaterial({color:css(full?'mark':'even'),wireframe:!full}));
    b.scale.set(.011,full?.035:.012,.018);b.position.set(x+Math.cos(a)*r,0,z+Math.sin(a)*r);b.rotation.y=-a;dock.add(b)}}
  go(new THREE.Vector3(x,0,z),new THREE.Vector3(x+r*1.6,r*2.4+.25,z+r*2.6))}
 paint();
}
let fly=null;
function go(t,p){fly={t,p};if(matchMedia('(prefers-reduced-motion:reduce)').matches){ctl.target.copy(t);cam.position.copy(p);fly=null}}
const V=(a,b,c)=>new THREE.Vector3(a,b,c);
const P=[['Times Square',40.758,-73.9855,'The busy centre of Midtown, with theatres and offices.'],
['Central Park',40.7826,-73.9656,'The big green park in the middle of upper Manhattan.'],
['Grand Central',40.7527,-73.9772,'Main train station. Commuters arrive here.'],
['Wall Street',40.7066,-74.009,'The financial district at the southern tip of Manhattan.'],
['Union Square',40.7359,-73.9911,'A meeting point of subway lines, shops and students.'],
['East Village',40.7265,-73.9815,'A residential area. Many people ride out in the morning.'],
['Harlem',40.8116,-73.9465,'A large neighbourhood north of Central Park.'],
['Williamsburg',40.714,-73.956,'A popular area in Brooklyn, across the East River.'],
['Downtown Brooklyn',40.692,-73.985,'Offices, courts and transit hubs in Brooklyn.'],
['Long Island City',40.7447,-73.9485,'The part of Queens facing Midtown.']];
const AREAS=[['Manhattan',40.775,-73.968],['Brooklyn',40.655,-73.95],['Queens',40.737,-73.875],['The Bronx',40.85,-73.895],['New Jersey',40.74,-74.062]];
{const park=new THREE.Mesh(new THREE.ShapeGeometry(shape([[-73.9819,40.7681],[-73.973,40.7644],[-73.9493,40.7969],[-73.9581,40.8006]])).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0x2e8b57,transparent:true,opacity:.55}));park.position.y=-.004;scene.add(park)}
$('cam').innerHTML='<option value="all">Whole city</option><option value="top">Top view, north up</option>'+P.map((p,i)=>`<option value="${i}">${p[0]}</option>`).join('');
$('names').innerHTML=P.map(p=>`<option value="${p[0]}">`).join('')+S.map(s=>`<option value="${s.name.replace(/"/g,'&quot;')}">`).join('');
function near(s){let best,d=1e9;P.forEach(p=>{const q=Math.hypot(X(s.lng)-X(p[2]),Z(s.lat)-Z(p[1]));if(q<d){d=q;best=p}});
 if(d<.3)return 'At '+best[0];const a=Math.atan2(X(s.lng)-X(best[2]),Z(best[1])-Z(s.lat)),w=['north','north-east','east','south-east','south','south-west','west','north-west'][(Math.round(a/(Math.PI/4))+8)%8];
 return `${d.toFixed(1)} km ${w} of ${best[0]}`}
function preset(v){if(sel>=0)select(-1);
 if(v=='all'){$('tip').textContent='';go(V(0,0,0),V(9,15,20))}else if(v=='top'){$('tip').textContent='North is at the top.';go(V(0,0,0),V(0,38,.1))}
 else{const p=P[v],c=V(X(p[2]),0,Z(p[1]));go(c,c.clone().add(V(.7,1.4,1.9)));$('tip').innerHTML=`<h2>${p[0]}</h2>${p[3]}`}
 $('cam').value=v}
const labels=[...P.map((p,i)=>({p,i})),...AREAS.map(p=>({p}))].map(l=>{const e=document.createElement(l.i==null?'div':'button');e.className='lb'+(l.i==null?' area':'');e.textContent=l.p[0];if(l.i!=null)e.onclick=()=>{stopTour();preset(l.i)};$('labels').append(e);l.e=e;l.v=V(X(l.p[2]),.05,Z(l.p[1]));return l});
const q=new THREE.Vector3();
function placeLabels(dist){const used=[],w=view.clientWidth,h=view.clientHeight;
 labels.forEach(l=>{q.copy(l.v).project(cam);const x=(q.x+1)/2*w,y=(1-q.y)/2*h,bw=l.e.offsetWidth||90;
  const ok=sel<0&&q.z<1&&x>0&&x<w&&y>30&&y<h&&(l.i!=null||dist>8)&&!used.some(u=>Math.abs(u[0]-x)<(u[2]+bw)/2&&Math.abs(u[1]-y)<28);
  l.e.style.visibility=ok?'visible':'hidden';if(ok){used.push([x,y,bw]);l.e.style.transform=`translate(${x}px,${y}px) translate(-50%,-100%)`}})}
const mini=$('mini'),mc=mini.getContext('2d'),mx=g=>(g+74.05)/.23*120,my=a=>(40.915-a)/.305*210;
function drawMini(){const css2=n=>'#'+css(n).getHexString();mc.clearRect(0,0,120,210);mc.fillStyle=css2('bld');
 G.coast.forEach(r=>{mc.beginPath();r.forEach((p,i)=>mc[i?'lineTo':'moveTo'](mx(p[0]),my(p[1])));mc.fill()});
 const lg=x=>x/84.2-73.96,lt=z=>40.745-z/111,a=mx(lg(ctl.target.x)),b=my(lt(ctl.target.z)),c=mx(lg(cam.position.x)),d=my(lt(cam.position.z)),n=Math.hypot(a-c,b-d)||1;
 mc.strokeStyle=mc.fillStyle=css2('mark');mc.lineWidth=2;mc.beginPath();mc.moveTo(a,b);mc.lineTo(a-(a-c)/n*18,b-(b-d)/n*18);mc.stroke();mc.beginPath();mc.arc(a,b,4,0,7);mc.fill();
 mc.fillStyle=css2('ink');mc.font='600 12px sans-serif';mc.fillText('N ↑',6,14)}
mini.onclick=e=>{const r=mini.getBoundingClientRect(),g=(e.clientX-r.left)/r.width*.23-74.05,a=40.915-(e.clientY-r.top)/r.height*.305,c=V(X(g),0,Z(a));stopTour();if(sel>=0)select(-1);go(c,c.clone().add(V(1.2,2.4,3.2)))};
let tour=0,stop=0;
function stopTour(){clearInterval(tour);tour=0;$('tour').textContent='Show me around'}
$('tour').onclick=()=>{if(tour)return stopTour();stop=0;preset(stop);$('tour').textContent='Stop tour';tour=setInterval(()=>{if(++stop>=P.length){stopTour();preset('all')}else preset(stop)},6000)};
ctl.addEventListener('start',stopTour);
$('find').onchange=e=>{const v=e.target.value.trim().toLowerCase();if(!v)return;stopTour();
 const p=P.findIndex(p=>p[0].toLowerCase()==v);if(p>=0)return preset(p);
 let i=S.findIndex(s=>s.name.toLowerCase()==v);if(i<0)i=S.findIndex(s=>s.name.toLowerCase().includes(v));
 if(i<0){$('tip').textContent='No station or place matches that. Try a street name.';return}
 $('cam').value='all';if($('type').value){$('type').value=''}$('tip').textContent='';select(i)};
ctl.addEventListener('start',()=>fly=null);
let down;const ray=new THREE.Raycaster();
R.domElement.addEventListener('pointerdown',e=>down=[e.clientX,e.clientY]);
R.domElement.addEventListener('pointerup',e=>{if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>5||e.button)return;
 const b=R.domElement.getBoundingClientRect();ray.setFromCamera({x:(e.clientX-b.left)/b.width*2-1,y:1-(e.clientY-b.top)/b.height*2},cam);
 const h=ray.intersectObject(towers)[0];if(h)select(h.instanceId)});
$('side').onclick=e=>{const b=e.target.closest('[data-i]');if(b)select(+b.dataset.i)};
$('hr').oninput=e=>{hour=+e.target.value;paint()};
$('play').onclick=()=>{playing=!playing;$('play').textContent=playing?'Pause':'Play day'};
$('mode').onchange=paint;$('type').onchange=()=>select(-1);$('cam').onchange=e=>{stopTour();preset(e.target.value)};
function size(){const w=view.clientWidth,h=view.clientHeight;R.setSize(w,h);cam.aspect=w/h;cam.updateProjectionMatrix()}
new ResizeObserver(size).observe(view);
new MutationObserver(paint).observe(document.documentElement,{attributes:true});matchMedia('(prefers-color-scheme:dark)').addEventListener('change',paint);
cam.position.set(9,15,20);size();paint();
R.setAnimationLoop(t=>{
 if(playing&&t-last>1100){last=t;hour=(hour+1)%24;paint()}
 const dist=cam.position.distanceTo(ctl.target),k=sel<0?Math.min(1,Math.max(.07,(dist-.8)/18)):1,size=Math.min(.13,Math.max(.018,dist*.011));
 const still=matchMedia('(prefers-reduced-motion:reduce)').matches;bikes.count=trips.length;
 trips.forEach(([ax,az,bx,bz],i)=>{const len=Math.hypot(bx-ax,bz-az)||1,u=((still?0:t*.00022/len)+i*.618)%1;
  o.position.set(ax+(bx-ax)*u,.008,az+(bz-az)*u);o.rotation.set(0,Math.atan2(az-bz,bx-ax),0);o.scale.setScalar(size);o.updateMatrix();bikes.setMatrixAt(i,o.matrix)});
 bikes.instanceMatrix.needsUpdate=true;o.rotation.set(0,0,0);o.scale.set(1,1,1);
 S.forEach((s,i)=>{H[i]+=(T[i]-H[i])*.12;o.position.set(X(s.lng),0,Z(s.lat));const w=H[i]?(sel<0?Math.max(.028,.09*k):i==sel?.05:.022):0;o.scale.set(w,(H[i]||0)*k,w);o.updateMatrix();towers.setMatrixAt(i,o.matrix);o.scale.set(1,1,1)});
 towers.instanceMatrix.needsUpdate=true;
 if(fly){ctl.target.lerp(fly.t,.08);cam.position.lerp(fly.p,.08);if(cam.position.distanceTo(fly.p)<.03)fly=null}
 ctl.update();{const d=cam.position.distanceTo(ctl.target);scene.fog.near=d*1.3+1;scene.fog.far=d*3.5+8;placeLabels(d)}drawMini();R.render(scene,cam)});

};
