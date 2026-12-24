// 3D view, both sections, operator screen and page controls.
import * as THREE from 'three';
import{clamp,sm,seg,lerp,T1,T2,Z0,Z1,path,openS,held,force,accel,dist,seated,lampOn,permit,STEPS,BASE_Y,armPose}from './10-logic.js';
import {OrbitControls} from 'three/examples/jsm/controls/OrbitControls.js';
import {RoomEnvironment} from 'three/examples/jsm/environments/RoomEnvironment.js';
import {mergeGeometries} from 'three/examples/jsm/utils/BufferGeometryUtils.js';
const D=JSON.parse(document.getElementById('data').textContent);
const V=(x,y,z)=>new THREE.Vector3(x,y,z),$=s=>document.querySelector(s);
const bytes=s=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return u.buffer};
// ---------- renderer
const R=new THREE.WebGLRenderer({antialias:true,preserveDrawingBuffer:false});R.setPixelRatio(Math.min(devicePixelRatio,1.75));R.shadowMap.enabled=true;R.shadowMap.type=THREE.PCFSoftShadowMap;R.toneMapping=THREE.NeutralToneMapping;R.toneMappingExposure=.92;$('#stage').prepend(R.domElement);
const S=new THREE.Scene();S.background=new THREE.Color('#e4e8ea');THREE.Object3D.DEFAULT_UP.set(0,0,1);
const pm=new THREE.PMREMGenerator(R);const envS=new RoomEnvironment();envS.rotation.x=Math.PI/2;S.environment=pm.fromScene(envS,.03).texture;S.environmentIntensity=.34;
const cam=new THREE.PerspectiveCamera(30,1,5,9000);cam.up.set(0,0,1);
S.add(new THREE.HemisphereLight('#ffffff','#b9c2c9',.55));
const sun=new THREE.DirectionalLight('#fff7ee',2.5);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.0006;sun.shadow.normalBias=.4;S.add(sun,sun.target);
const orbit=new OrbitControls(cam,R.domElement);orbit.enableDamping=false;orbit.minDistance=60;orbit.maxDistance=3500;let free=false;orbit.addEventListener('start',()=>setView('free'));
// ---------- materials
const M=(c,m=0,r=.5,o={})=>new THREE.MeshStandardMaterial({color:c,metalness:m,roughness:r,...o});
const tex=u=>{const t=new THREE.TextureLoader().load(u,()=>{dirty=true});t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t};
let dirty=true;
const tin=new Set(['#d2d1c7','#b0a998','#cccccc','#dbbc7e','#d9a640']);
const cm=D.mats.map((c,i)=>i==14?M('#ffd9a0',0,.2,{transparent:true,opacity:.7}):M(c,tin.has(c)?.85:0,tin.has(c)?.38:.55));
const faceTop=M('#ffffff',.05,.42,{map:tex(D.top)}),faceBot=M('#ffffff',.05,.42,{map:tex(D.bot)}),faceBlue=M('#ffffff',.05,.42,{map:tex(D.blue)}),edge=M('#6d1016',0,.7),edgeB=M('#173f80',0,.7),backB=M('#1c4f9c',.05,.45);
// ---------- board
const geo=(q,dz=0)=>{const p=new Int16Array(bytes(q.p)),f=new Float32Array(p.length);for(let i=0;i<p.length;i++)f[i]=p[i]/1000+(i%3==2?dz:0);const n=new Int8Array(bytes(q.n)),h=new Float32Array(n.length);for(let i=0;i<n.length;i++)h[i]=n[i]/127;
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(f,3));g.setAttribute('normal',new THREE.BufferAttribute(h,3));g.setIndex(new THREE.BufferAttribute(q.w==4?new Uint32Array(bytes(q.i)):new Uint16Array(bytes(q.i)),1));return g};
const pcbGeo=(()=>{const g=geo(D.board.PCB[0],.09).toNonIndexed(),p=g.attributes.position,n=g.attributes.normal,b=[[],[],[]];
 for(let i=0;i<p.count;i+=3){const z=n.getZ(i);b[z>.7?0:z<-.7?1:2].push(i)}
 const P=[],N=[],U=[];const o=new THREE.BufferGeometry();let s=0;b.forEach((l,m)=>{for(const i of l)for(let k=i;k<i+3;k++){P.push(p.getX(k),p.getY(k),p.getZ(k));N.push(n.getX(k),n.getY(k),n.getZ(k));U.push((p.getX(k)+27.5)/55,(p.getY(k)+21)/42)}o.addGroup(s,l.length*3,m);s+=l.length*3});
 o.setAttribute('position',new THREE.Float32BufferAttribute(P,3));o.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));o.setAttribute('uv',new THREE.Float32BufferAttribute(U,2));return o})();
const sh=(m,c=true,r=true)=>{m.castShadow=c;m.receiveShadow=r;return m};
const compGeo={};for(const[r,l]of Object.entries(D.board))if(r!='PCB')compGeo[r]=l.map(q=>[q.m,geo(q)]);
const merged=(()=>{const by={};for(const l of Object.values(compGeo))for(const[m,g]of l)(by[m]??=[]).push(g.index.array instanceof Uint32Array?g:(g.clone().setIndex(new THREE.BufferAttribute(new Uint32Array(g.index.array),1))));return Object.entries(by).map(([m,l])=>[+m,mergeGeometries(l)])})();
const plainBoard=blue=>{const g=new THREE.Group();g.add(sh(new THREE.Mesh(pcbGeo,blue?[faceBlue,backB,edgeB]:[faceTop,faceBot,edge])));for(const[m,q]of merged)g.add(sh(new THREE.Mesh(q,cm[m])));return g};
const hero=new THREE.Group(),heroC={};hero.add(sh(new THREE.Mesh(pcbGeo,[faceTop,faceBot,edge])));for(const[r,l]of Object.entries(compGeo)){const g=new THREE.Group();for(const[m,q]of l)g.add(sh(new THREE.Mesh(q,cm[m])));hero.add(g);heroC[r]=g}
// order in which the parts are placed on the board
const W=[{t:3.2,r:'J1 F1 D1 D2 D3 C1 C2 U1 C3 C4 L1 C5 C6 C7 R1 R2 FB1 C8 R3 R4 C9'},{t:4.9,r:'U4 C12 C13 C14 C15 C16 C17 C18 C19 C20 C21 Y1 SW1 R11'},{t:6.5,r:'U5 R12 R13 R14 R15 C22 C23 C24 C25 C26 C27 C28 C29 J5 J6'},{t:8.1,r:'U7 C32 C33 R16 R17 R18 R19 U6 C30 C31'},{t:9.6,r:'U2 C10 C11 D4 R5 J2 U3 R6 R7 J3 Q1 R8 R9 R10 J7 D5 D6 R20 R21'}];
const drop={};W.forEach(w=>{const l=w.r.split(' ');l.forEach((r,i)=>drop[r]=w.t+i/l.length*.85)});for(const r in heroC)drop[r]??=10;
// ---------- gripper
const sg=D.shapes.map(s=>{const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(new Float32Array(bytes(s.p)),3));g.setAttribute('normal',new THREE.BufferAttribute(new Float32Array(bytes(s.n)),3));g.setIndex(new THREE.BufferAttribute(new Uint32Array(bytes(s.i)),1));return g});
const glass=new THREE.MeshPhysicalMaterial({color:'#dff0f6',transparent:true,opacity:.2,roughness:.06,metalness:0,clearcoat:1,side:THREE.DoubleSide,depthWrite:false});
const matC={},gm=b=>b.id=='board_cover'?glass:matC[b.c+b.mt]??=/6061|steel|stainless/.test(b.mt)?M(b.c,.72,/stainless/.test(b.mt)?.32:.46):/5052/.test(b.mt)?M('#b3161f',.25,.42):/TPU/.test(b.mt)?M('#26282b',0,.85):M(b.c,0,.62);
const cellM=[M('#cfd3d6',.72,.42,{emissive:'#f08a24',emissiveIntensity:0}),M('#cfd3d6',.72,.42,{emissive:'#f08a24',emissiveIntensity:0})];
const G=new THREE.Group(),G0=new THREE.Group(),GR=new THREE.Group(),GL=new THREE.Group();G.add(G0,GR,GL);S.add(G);const P={};
for(const b of D.bodies){const h=new THREE.Group(),m=sh(new THREE.Mesh(sg[b.s],b.id=='cell_right'?cellM[0]:b.id=='cell_left'?cellM[1]:gm(b)),b.id!='board_cover');m.matrixAutoUpdate=false;m.matrix.fromArray(b.x);h.add(m);if(b.id=='board_cover'){m.renderOrder=5;const e=new THREE.LineSegments(new THREE.EdgesGeometry(sg[b.s],35),new THREE.LineBasicMaterial({color:'#5d8ea3',transparent:true,opacity:.65}));h.add(e)}
 const mv=/_right/.test(b.id)&&!/^(side|wrist|cover)/.test(b.id)?GR:/_left/.test(b.id)&&!/^(side|wrist|cover)/.test(b.id)?GL:G0;mv.add(h);P[b.id]=h}
P.stop_right&&GR.add(P.stop_right);P.stop_left&&GL.add(P.stop_left);
const pick=re=>Object.entries(P).filter(([k])=>re.test(k)).map(([,v])=>v);
const frame=pick(/^(body|side|wrist|bridge|front|back|motor|pinion|rail|robot|frame|cover_screws|carriage|block|rack|stop|spacers)/),scr=pick(/^board_screws/),SIDE=[['right',1],['left',-1]].map(([s,k])=>({k,cell:P['cell_'+s],bolt:pick(new RegExp('^cell_bolts_'+s)),foot:[P['foot_'+s],P['pad_'+s],...pick(new RegExp('^pad_screws_'+s))],fb:pick(new RegExp('^foot_bolts_'+s))}));
G0.add(hero);
const PALM=V(0,16.4,56);
// sensing hints
const beam=new THREE.Mesh(new THREE.ConeGeometry(13,54,40,1,true),new THREE.MeshBasicMaterial({color:'#f08a24',transparent:true,opacity:.22,side:THREE.DoubleSide,depthWrite:false}));beam.rotation.x=Math.PI/2;beam.position.set(0,-2.2,28);beam.renderOrder=6;G0.add(beam);
const arrow=k=>{const a=new THREE.Group(),m=new THREE.MeshBasicMaterial({color:'#e0561b',transparent:true});const c=new THREE.Mesh(new THREE.CylinderGeometry(1.6,1.6,20,20),m),h=new THREE.Mesh(new THREE.ConeGeometry(4.4,9,24),m);c.rotation.z=h.rotation.z=k*Math.PI/2;c.position.x=k*14;h.position.x=k*1;a.add(c,h);a.position.set(k*44,-26,6);a.m=m;return a};const ar=[arrow(1),arrow(-1)];GR.add(ar[0]);GL.add(ar[1]);
// ---------- station
const blueB=plainBoard(true);S.add(blueB);
const ST=new THREE.Group();S.add(ST);
const box=(x,y,z,m,px,py,pz,p=ST)=>{const o=sh(new THREE.Mesh(new THREE.BoxGeometry(x,y,z),m));o.position.set(px,py,pz);p.add(o);return o},cyl=(d,h,m,px,py,pz,p=ST)=>{const o=sh(new THREE.Mesh(new THREE.CylinderGeometry(d/2,d/2,h,48),m));o.rotation.x=Math.PI/2;o.position.set(px,py,pz);p.add(o);return o};
const wall=M('#e9ecee',0,.95),bench=M('#dfe3e6',.1,.5),leg=M('#9aa3aa',.4,.5),tray=M('#3b4a57',0,.7),tr2=M('#52636f',0,.7);
{const f=sh(new THREE.Mesh(new THREE.PlaneGeometry(7000,7000),M('#c9ced1',0,.9)),false);f.position.z=-880;ST.add(f);const w=sh(new THREE.Mesh(new THREE.PlaneGeometry(7000,4000),wall),false);w.rotation.x=Math.PI/2;w.position.set(0,1700,1000);ST.add(w);const l=sh(new THREE.Mesh(new THREE.PlaneGeometry(6000,4000),wall),false);l.rotation.set(Math.PI/2,Math.PI/2,0);l.position.set(-2600,0,1000);ST.add(l)}
box(1500,900,36,bench,140,190,-18);for(const x of[-570,850])for(const y of[-220,600])box(46,46,844,leg,x,y,-458);
box(130,230,24.7,tray,-150,0,12.35);for(const y of[-72,0,72])box(40,34,22,tr2,-150,y,19);for(const x of[-218,-82])box(4,230,29,tray,x,0,14.5);
box(170,170,40,M('#eceeef',0,.45),150,10,20);cyl(8,70,leg,220,90,75);box(40,34,30,M('#2f6f8f',0,.5),150,0,55);
const lampM=M('#8fa396',0,.35,{emissive:'#1fbf55',emissiveIntensity:0});cyl(24,30,lampM,220,90,118);
for(const y of[-72,72]){const b=plainBoard(true);b.position.set(-150,y,31.7);ST.add(b)}
// operator panel
const HW=1600,HH=900,hc=document.createElement('canvas');hc.width=HW;hc.height=HH;const hx=hc.getContext('2d'),ht=new THREE.CanvasTexture(hc);ht.colorSpace=THREE.SRGBColorSpace;ht.anisotropy=8;ht.generateMipmaps=true;
const mon=new THREE.Group();mon.position.set(500,215,0);mon.rotation.z=-.2;ST.add(mon);const dk=M('#30363b',.3,.45);box(512,26,302,dk,0,14,262,mon);box(60,30,110,leg,0,34,62,mon);box(230,150,10,leg,0,34,5,mon);
const scrM=new THREE.MeshBasicMaterial({map:ht,toneMapped:false});const scrn=new THREE.Mesh(new THREE.PlaneGeometry(484,272.25),scrM);scrn.rotation.x=Math.PI/2;scrn.position.set(0,.6,262);mon.add(scrn);
// robot arm, UR5e link lengths
const arm=new THREE.Group();ST.add(arm);const al=M('#d3d8dc',.35,.42),cap=M('#5f9fcb',.05,.45),jnt=M('#aeb6bc',.4,.4);
const UC=new THREE.CylinderGeometry(1,1,1,48),UP=V(0,1,0);const link=(d,m)=>{const o=sh(new THREE.Mesh(UC,m));arm.add(o);return(a,b)=>{const v=b.clone().sub(a),L=v.length();o.position.copy(a).addScaledVector(v,.5);o.quaternion.setFromUnitVectors(UP,v.normalize());o.scale.set(d/2,L,d/2)}};
const A={base:link(150,jnt),b2:link(128,al),sh:link(122,al),shc:link(124,cap),up:link(96,al),el:link(104,al),elc:link(106,cap),fo:link(78,al),w1:link(76,al),w1c:link(78,cap),w2:link(76,al),w2c:link(78,cap),w3:link(76,al),w3r:link(79,cap),w3e:link(66,jnt)};
const BX=V(0,BASE_Y,0);
function setArm(f){const{off,Rr,th,rw,zw,s,er,ez}=armPose(f.x,f.y,f.z);
 // p = R r + off l, with l = r turned -90 deg
 const r=V(Math.cos(th),Math.sin(th),0),l=V(Math.sin(th),-Math.cos(th),0),Z=V(0,0,1);const at=(a,b,c)=>BX.clone().addScaledVector(r,a).addScaledVector(l,b).addScaledVector(Z,c);
 
 A.base(at(0,0,0),at(0,0,28));A.b2(at(0,0,28),at(0,0,104));A.b2(at(0,0,28),at(0,0,s+58));A.sh(at(0,-56,s),at(0,186,s));A.shc(at(0,186,s),at(0,200,s));
 A.up(at(0,132,s),at(er,132,ez));A.el(at(er,-30,ez),at(er,176,ez));A.elc(at(er,176,ez),at(er,188,ez));A.fo(at(er,14,ez),at(rw,14,zw));A.w1(at(rw,-28,zw),at(rw,172,zw));A.w1c(at(rw,172,zw),at(rw,181,zw));
 A.w2(at(rw,off,zw),at(Rr+38,off,zw));A.w2c(at(Rr+38,off,zw),at(Rr+47,off,zw));A.w3(at(Rr,off,zw),at(Rr,off,f.z+13));A.w3r(at(Rr,off,f.z+13),at(Rr,off,f.z+21));A.w3e(at(Rr,off,f.z),at(Rr,off,f.z+13))}
// ---------- operator screen
const FN='Bahnschrift,"DIN Alternate","Roboto Condensed","Arial Narrow",Arial,sans-serif';
const tx=(s,x,y,z,c='#1d262c',a='left',w=400)=>{hx.font=`${w} ${z}px ${FN}`;hx.fillStyle=c;hx.textAlign=a;hx.textBaseline='alphabetic';hx.fillText(s,x,y)};
const pan=(x,y,w,h,s)=>{hx.fillStyle='#e9ebec';hx.fillRect(x,y,w,h);hx.strokeStyle='#aab1b6';hx.lineWidth=2;hx.strokeRect(x+1,y+1,w-2,h-2);tx(s,x+20,y+38,26,'#4a555d','left',600)};
let hk=-1;function hmi(t){t=Math.round(t*10)/10;if(t===hk)return;hk=t;const c=hx;c.fillStyle='#cfd4d7';c.fillRect(0,0,HW,HH);
 c.fillStyle='#26343f';c.fillRect(0,0,HW,92);tx('CELL 01',28,60,42,'#fff','left',700);tx('PCB test station',200,60,34,'#c9d4db');
 const done=t>=21,testing=t>=8.5&&t<11.6;const st=done?['COMPLETE','#5b6871']:testing?['TESTING','#1f6fb2']:['RUNNING','#2c8a4b'];c.fillStyle=st[1];c.fillRect(1000,20,250,52);tx(st[0],1125,58,34,'#fff','center',700);tx('AUTO',1310,59,34,'#fff','left',600);
 const s=clamp(t,0,21);tx(`${String(Math.floor(s/60)).padStart(2,'0')}:${(s%60).toFixed(1).padStart(4,'0')}`,1572,60,40,'#fff','right',600);
 // force
 pan(24,116,470,560,'Grip force');const mx=15,by=600,bh=400;[['Left',0,90],['Right',1,290]].forEach(([n,k,x])=>{const f=force(t,k);c.fillStyle='#c3c9cd';c.fillRect(x,by-bh,64,bh);c.fillStyle='#b9d2c0';c.fillRect(x,by-bh*12/mx,64,bh*7/mx);c.fillStyle=f>12?'#c0261c':'#1c3f63';c.fillRect(x+14,by-bh*f/mx,36,bh*f/mx);c.fillStyle='#b3261e';c.fillRect(x-8,by-bh*12/mx-2,80,4);
  tx(f.toFixed(1),x+80,by-150,60,'#10212e','left',700);tx('N',x+80,by-112,28,'#4a555d');tx(n,x+32,by+44,28,'#1d262c','center',600)});for(const v of[0,5,10,15])tx(String(v),80,by-bh*v/mx+9,22,'#4a555d','right');
 // trend
 pan(514,116,560,344,'Force, last 10 s');const x0=566,y0=420,w=484,h=232;c.strokeStyle='#c3c9cd';c.lineWidth=2;for(const v of[0,5,10,15]){const y=y0-h*v/mx;c.beginPath();c.moveTo(x0,y);c.lineTo(x0+w,y);c.stroke();tx(String(v),x0-10,y+8,22,'#4a555d','right')}
 c.strokeStyle='#b3261e';c.setLineDash([10,8]);c.beginPath();c.moveTo(x0,y0-h*12/mx);c.lineTo(x0+w,y0-h*12/mx);c.stroke();c.setLineDash([]);tx('limit 12 N',x0+w,y0-h*12/mx-9,22,'#b3261e','right');
 [['#1c3f63',0],['#d07a1b',1]].forEach(([q,k])=>{c.strokeStyle=q;c.lineWidth=4;c.beginPath();for(let i=0;i<=242;i++){const tt=t-10+i/242*10;const y=y0-h*(tt<0?0:force(tt,k))/mx-k*3;i?c.lineTo(x0+i*2,y):c.moveTo(x0,y)}c.stroke()});tx('Left',880,154,24,'#1c3f63','left',600);tx('Right',960,154,24,'#b06211','left',600);
 // distance, movement
 const mini=(x,n,v,u,f)=>{pan(x,480,270,196,n);tx(v,x+20,592,68,'#10212e','left',700);const wv=c.measureText(v).width;tx(u,x+30+wv,592,28,'#4a555d');c.fillStyle='#c3c9cd';c.fillRect(x+20,628,230,20);c.fillStyle='#1c3f63';c.fillRect(x+20,628,230*clamp(f),20)};
 const d=dist(t),a=accel(t);mini(514,'Distance',d.toFixed(0),'mm',d/200);mini(804,'Movement',a.toFixed(1),'m/s²',a/3);
 // sequence
 pan(1094,116,482,560,'Sequence');STEPS.forEach(([n,q,e],i)=>{const y=186+i*68,on=t>=q&&t<e,ok=t>=e;if(on){c.fillStyle='#1f6fb2';c.fillRect(1108,y-8,454,56)}c.fillStyle=on?'#fff':ok?'#2c8a4b':'#aab1b6';c.beginPath();c.arc(1138,y+20,13,0,7);c.fill();if(ok){c.strokeStyle='#fff';c.lineWidth=3.5;c.beginPath();c.moveTo(1132,y+20);c.lineTo(1137,y+26);c.lineTo(1145,y+14);c.stroke()}tx(n,1168,y+31,32,on?'#fff':ok?'#1d262c':'#66727a','left',on?700:400)});
 // status
 const lamp=(x,n,on,yes,no,col)=>{c.fillStyle='#e9ebec';c.fillRect(x,696,376,96);c.strokeStyle='#aab1b6';c.lineWidth=2;c.strokeRect(x+1,697,374,94);c.fillStyle=on?col:'#aab1b6';c.beginPath();c.arc(x+44,744,20,0,7);c.fill();tx(n,x+82,734,24,'#4a555d');tx(on?yes:no,x+82,772,32,'#10212e','left',700)};
 lamp(24,'Finger closing',permit(t),'Allowed','Stopped','#2c8a4b');lamp(416,'Board in gripper',held(t),'Held','Not held','#2c8a4b');lamp(808,'Test station',seated(t),'Board seated','Empty','#2c8a4b');lamp(1200,'Alarms',false,'','None','#c0261c');
 const cur=STEPS.find(([,q,e])=>t>=q&&t<e);c.fillStyle='#26343f';c.fillRect(0,816,HW,84);tx(done?'Cycle complete. Board returned to tray.':cur?cur[0]:'',28,870,34,'#fff','left',600);tx('Operator view',1572,870,28,'#c9d4db','right');ht.needsUpdate=true}
// ---------- captions
const C1=[[0,2.9,'The sensor board','55 × 42 mm, four copper layers.'],[2.9,4.6,'Power','24 V comes in and is turned into 3.3 V.'],[4.6,6.2,'Controller','Reads every sensor and decides when the grip is strong enough.'],[6.2,7.8,'Force measurement','A precise converter and two plugs for the load cells.'],[7.8,9.3,'Distance and motion','One sensor sees the object. The other feels slips and knocks.'],[9.3,11.2,'Connections','CAN, USB-C and the motor link.'],[11.2,15.2,'Sensor board, complete','Everything the gripper needs to feel what it holds.'],[15.2,19.8,'Into the gripper','The board turns to face the object and mounts under the bracket.'],[19.8,23.4,'Clear cover','Protects the board. An opening keeps the distance sensor’s view free.'],[23.4,28.6,'Load cells','One in each finger. They bend very slightly when the fingers squeeze.'],[28.6,31,'Fingertips','Grooved pads hold a board by its edges only.'],[31,99,'Ready to sense','Force from both fingers, distance from the palm, motion from the board.']];
const C2=[[0,2,'Approach','The robot lowers the gripper over a board in the tray.'],[2,2.9,'Grip','The fingers close until the load cells feel the board.'],[2.9,7,'Move','The board is carried by its edges to the test station.'],[7,11.6,'Test','The board is released, and the lamp turns green once it is seated.'],[11.6,13.8,'Pick up','The gripper takes the board again.'],[13.8,18.2,'Return','The board goes back to its place in the tray.'],[18.2,99,'Done','The cycle can start again.']];
// ---------- labels: [t0,t1,anchor,text,dx,dy]
const bp=(x,y,z=2)=>()=>hero.localToWorld(V(x,y,z));const gp=(o,x,y,z)=>()=>o.localToWorld(V(x,y,z));
const LB=[[11.6,15,bp(.5,-3),'Controller',70,-330],[11.6,15,bp(-11,-10.5),'Force converter',-400,-10],[11.6,15,bp(4,-12.5),'Motion sensor',440,10],[11.6,15,bp(0,-18.6),'Distance sensor',0,130],[11.6,15,bp(-13.3,-17.8,4),'Load cell plug 1',-280,100],[11.6,15,bp(13.3,-17.8,4),'Load cell plug 2',280,100],[11.6,15,bp(-13,14,10),'24 V and CAN',-330,30],[11.6,15,bp(23.5,-3,3),'USB-C',210,-50],
 [21.2,23.4,gp(G0,-20,-8,44),'Clear cover',-190,70],[21.2,23.4,gp(G0,0,-2,44),'Opening for the distance sensor',150,110],[25.4,28.6,gp(GR,50,-6,54),'Load cell',150,-30],[25.4,28.6,gp(GL,-50,-6,54),'Load cell',-150,-30],
 [33.2,37,gp(GR,50,-6,60),'Right finger force',150,-60],[33.2,37,gp(GL,-50,-6,60),'Left finger force',-150,-60],[33.2,37,gp(G0,6,-4,30),'Distance to the board',210,30],[33.2,37,gp(G0,-14,-3,52),'Slip and knocks',-190,40]];
const lay=$('#labels'),svg=$('#lines');LB.forEach(l=>{const e=document.createElement('div');e.className='lb';e.textContent=l[3];lay.append(e);const p=document.createElementNS('http://www.w3.org/2000/svg','g');p.innerHTML='<path class="h"/><path/><circle r="4.5"/>';svg.append(p);l.e=e;l.p=p});
// ---------- camera keys: t, azimuth from the front, elevation, distance, target
const K1=[[0,-28,38,140,0,2,17],[3,-14,52,118,0,2,18],[10.5,14,50,116,0,2,18],[12,0,58,122,0,1,18],[15,0,58,122,0,1,18],[17.2,-24,4,600,0,8,88],[19.4,-20,-16,340,0,10,72],[23,-14,-20,290,0,10,66],[24.4,-18,2,440,0,4,70],[28.4,16,4,440,0,4,70],[31,20,6,410,0,2,60],[33.2,10,5,410,0,0,60],[37,-8,8,450,0,0,66]];
const K2=[[0,-10,13,1500,150,60,215],[1.8,-16,10,900,-20,40,140],[2.9,-20,9,620,-110,10,90],[4.2,-10,12,1150,90,60,190],[6.6,-6,10,1000,190,50,170],[8.2,-2,9,1000,230,60,180],[9.2,-10,4,960,385,190,262],[11.2,-9,4,940,390,190,262],[12.6,-6,10,1000,220,50,175],[14.4,-10,12,1150,120,60,190],[17.4,-14,11,980,10,50,150],[20,-10,13,1350,130,60,205],[23,-10,13,1450,150,60,212]];
const KS=[0,-11.5,1,600,500,212,258];
function camAt(K,t){let i=0;while(i<K.length-2&&t>=K[i+1][0])i++;const a=K[i],b=K[i+1],k=sm((t-a[0])/(b[0]-a[0]));return a.map((v,j)=>lerp(v,b[j],k))}
let asp=1;function putCam(k){const f=Math.max(1,1.62/asp);const a=k[1]*Math.PI/180,e=k[2]*Math.PI/180,d=k[3]*f,T=V(k[4],k[5],k[6]);cam.position.set(T.x+d*Math.sin(a)*Math.cos(e),T.y-d*Math.cos(a)*Math.cos(e),T.z+d*Math.sin(e));cam.lookAt(T);orbit.target.copy(T)}
// ---------- state at a moment
let sec=1,t=0,playing=true,view='auto';
function setOpen(o){GR.position.x=o;GL.position.x=-o;P.pinion.children[0].matrix.copy(new THREE.Matrix4().makeRotationZ(-o*7.162*Math.PI/180)).setPosition(0,31,107)}
const show=(l,v)=>l.forEach(o=>o.visible=v),off=(l,x,y,z)=>l.forEach(o=>o.position.set(x,y,z));
function s1(t){ST.visible=false;G.position.set(0,0,0);S.background.set('#e4e8ea');sun.position.set(-160,-260,420);sun.target.position.set(0,0,30);Object.assign(sun.shadow.camera,{left:-170,right:170,top:190,bottom:-170,near:50,far:1000});
 for(const r in heroC){const k=clamp((t-drop[r])/.55),g=heroC[r];g.visible=k>0;g.position.z=(1-sm(k))*34}
 // board pose
 const fl=seg(t,15.4,17.4),up=seg(t,17.8,19.4),spin=(1-seg(t,0,3))*-.9;hero.position.set(0,lerp(0,PALM.y,seg(t,15.4,17.4)),lerp(18,PALM.z,up)-lerp(0,14,fl)*(1-up));hero.rotation.set(0,Math.PI*fl,spin*(1-fl));
 const fr=seg(t,15.6,17.6);show(frame,t>15.6);off(frame,0,0,(1-fr)*230);setOpen(10);
 const cv=seg(t,19.8,21.2);P.board_cover.visible=t>19.8;P.board_cover.position.set(0,0,(1-cv)*-60);scr.forEach((o,i)=>{const k=seg(t,21.2+i*.22,22+i*.22);o.visible=t>21.1+i*.22;o.position.set(0,0,(1-k)*-34)});
 SIDE.forEach((s,j)=>{const a=23.6+j*.5,k=seg(t,a,a+1.5);s.cell.visible=t>a;s.cell.position.set(0,-(1-k)*95,-(1-k)*20);s.bolt.forEach((o,i)=>{const q=a+1.5+i*.25,z=seg(t,q,q+.7);o.visible=t>q;o.position.set(s.k*(1-z)*34,0,0)});const f=28.6+j*.25,v=seg(t,f,f+1.1);s.foot.forEach(o=>{o.visible=t>f;o.position.set(0,0,(1-v)*-55)});s.fb.forEach((o,i)=>{const q=f+1+i*.18,z=seg(t,q,q+.55);o.visible=t>q;o.position.set(-s.k*(1-z)*22,0,0)})});
 const gl=seg(t,25.6,26.2)*(1-seg(t,28,28.8))*.42+seg(t,33.2,33.8)*.3;cellM.forEach(m=>m.emissiveIntensity=gl*(.8+.2*Math.sin(t*4)));
 blueB.visible=t>31;blueB.position.set(0,0,lerp(-70,6.8,seg(t,31,32.3)));setOpen(10-10*seg(t,32.3,33.1));const h=seg(t,33.2,33.8);beam.visible=h>0;beam.material.opacity=.24*h;ar.forEach((a,i)=>{a.visible=h>0;a.m.opacity=h;a.position.x=(i?-1:1)*(46+3*Math.sin(t*3))});hero.visible=true;return camAt(K1,t)}
function s2(t){ST.visible=true;S.background.set('#e9ecee');for(const r in heroC){heroC[r].visible=true;heroC[r].position.z=0}hero.position.copy(PALM);hero.rotation.set(0,Math.PI,0);for(const o of Object.values(P)){o.visible=true;o.position.set(0,0,0)}cellM.forEach(m=>m.emissiveIntensity=0);beam.visible=false;ar.forEach(a=>a.visible=false);
 const[x,z]=path(t);G.position.set(x,0,z);setOpen(openS(t));setArm(V(x,0,z+200));blueB.visible=true;held(t)?blueB.position.set(x,0,z+6.8):t>=7.25&&t<13.55?blueB.position.set(150,0,Z1+6.8):blueB.position.set(-150,0,Z0+6.8);
 lampM.emissiveIntensity=lampOn(t)?1.6:0;lampM.color.set(lampOn(t)?'#3ddc78':'#8fa396');sun.position.set(-500,-700,1300);sun.target.position.set(100,100,50);Object.assign(sun.shadow.camera,{left:-800,right:900,top:900,bottom:-700,near:200,far:3200});hmi(t);return view=='screen'?KS:camAt(K2,t)}
let lastS=0;function draw(){const k=sec==1?s1(t):s2(t);if(lastS!=sec){sun.shadow.camera.updateProjectionMatrix();lastS=sec}if(view!='free')putCam(k);else orbit.update();S.updateMatrixWorld();R.render(S,cam);ui()}
// ---------- page
const w3=V(0,0,0);let W0=1,H0=1;
function ui(){const L=sec==1?C1:C2,c=L.find(q=>t>=q[0]&&t<q[1])||L.at(-1);if($('#cap h2').textContent!=c[2]){$('#cap h2').textContent=c[2];$('#cap p').textContent=c[3]}
 const sc=clamp(W0/1300,.42,1.05);LB.forEach(l=>{const on=sec==1&&view!='free'&&t>l[0]&&t<l[1],a=on?Math.min(seg(t,l[0],l[0]+.45),1-seg(t,l[1]-.35,l[1])):0;l.e.style.opacity=a;l.p.style.opacity=a;if(!a)return;w3.copy(l[2]()).project(cam);const x=(w3.x+1)/2*W0,y=(1-w3.y)/2*H0,b=l.e.offsetWidth/2,X=clamp(x+l[4]*sc,b+8,W0-b-8),Y=clamp(y+l[5]*sc,20,H0-20);l.e.style.transform=`translate(${X-b}px,${Y-15}px)`;for(const q of l.p.querySelectorAll('path'))q.setAttribute('d',`M${x} ${y}L${X} ${Y}`);const o=l.p.lastChild;o.setAttribute('cx',x);o.setAttribute('cy',y)});
 $('#f1').style.width=(sec==1?t/T1:1)*100+'%';$('#f2').style.width=(sec==2?t/T2:0)*100+'%';$('#b1').setAttribute('aria-pressed',sec==1);$('#b2').setAttribute('aria-pressed',sec==2);$('#play').textContent=playing?'Pause':ended()?'Replay':'Play';$('#scr').hidden=sec!=2;$('#scr').setAttribute('aria-pressed',view=='screen');$('#fol').hidden=view!='free';$('#cap').hidden=view=='screen'}
const ended=()=>sec==2&&t>=T2;function setView(v){view=v;dirty=true}function go(s,x=0){sec=s;t=x;if(view=='screen'&&s==1)view='auto';dirty=true}
const toggle=()=>{if(ended()){go(1);playing=true}else playing=!playing;dirty=true};
$('#play').onclick=toggle;$('#b1').onclick=()=>{go(1);playing=true;setView('auto')};$('#b2').onclick=()=>{go(2);playing=true;setView('auto')};$('#scr').onclick=()=>setView(view=='screen'?'auto':'screen');$('#fol').onclick=()=>setView('auto');
[['#t1',1,T1],['#t2',2,T2]].forEach(([q,s,T])=>{const e=$(q),f=v=>{const r=e.getBoundingClientRect();go(s,clamp((v.clientX-r.left)/r.width)*T*.9999)};e.onpointerdown=v=>{e.setPointerCapture(v.pointerId);playing=false;f(v)};e.onpointermove=v=>{if(e.hasPointerCapture(v.pointerId))f(v)}});
addEventListener('keydown',e=>{if(e.target.tagName=='BUTTON'&&e.key==' ')return;if(e.key==' '){e.preventDefault();toggle()}else if(e.key=='1')$('#b1').click();else if(e.key=='2')$('#b2').click();else if(e.key=='ArrowRight'||e.key=='ArrowLeft')go(sec,clamp(t+(e.key=='ArrowRight'?1:-1),0,sec==1?T1-.01:T2))});
function size(){const e=$('#stage');W0=e.clientWidth;H0=e.clientHeight;asp=W0/H0;R.setSize(W0,H0);cam.aspect=asp;cam.updateProjectionMatrix();svg.setAttribute('viewBox',`0 0 ${W0} ${H0}`);dirty=true}new ResizeObserver(size).observe($('#stage'));size();
if(matchMedia('(prefers-reduced-motion: reduce)').matches)playing=false;
let last=performance.now();function loop(n){const dt=Math.min(.1,(n-last)/1000);last=n;if(playing){t+=dt;if(sec==1&&t>=T1)go(2);if(sec==2&&t>=T2){t=T2;playing=false}dirty=true}if(dirty||view=='free'){dirty=false;draw()}requestAnimationFrame(loop)}
window.__go=(s,x,v)=>{playing=false;view=v||'auto';go(s,x);draw()};document.fonts?.ready.then(()=>{hk=-1;dirty=true});requestAnimationFrame(loop);$('#load').remove();
