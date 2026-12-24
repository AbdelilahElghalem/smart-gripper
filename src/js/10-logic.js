// Timing, path, sensor readings and arm geometry of the test run. No drawing here, so the tests can use it too.
// Lengths in mm, time in s, force in N. All readings are scripted, not measured.
const clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),sm=x=>{x=clamp(x);return x*x*x*(x*(x*6-15)+10)},seg=(t,a,b)=>sm((t-a)/(b-a)),lerp=(a,b,k)=>a+(b-a)*k;
// ---------- timing: length of section 1 and section 2
const T1=37,T2=22.4;
// path of the gripper in section 2, same moves as the first version
const Z0=25.1,Z1=65.1,mvv=(t,a,b,x0,x1,z0,z1)=>{const u=clamp((t-a)/(b-a)),zt=Math.max(z0,z1)+90;return[lerp(x0,x1,sm((u-.14)/.72)),u<.5?lerp(z0,zt,sm(u/.42)):lerp(zt,z1,sm((u-.58)/.42))]};
function path(t){if(t<2)return[-150,lerp(Z0+110,Z0,seg(t,.2,1.8))];if(t<8.2)return mvv(t,3,6.8,-150,150,Z0,Z1);if(t<11.6)return[150,lerp(Z1,Z1+75,seg(t,8.3,9.3))];if(t<13.8)return[150,lerp(Z1+75,Z1,seg(t,11.6,12.6))];if(t<19)return mvv(t,14,17.8,150,-150,Z1,Z0);return[-150,lerp(Z0,Z0+110,seg(t,19.2,20.6))]}
const openS=t=>10-10*(seg(t,2,2.8)-seg(t,7.2,7.9)+seg(t,12.8,13.6)-seg(t,18.2,18.9));
const held=t=>(t>=2.75&&t<7.25)||(t>=13.55&&t<18.25);
const force=(t,k)=>{const f=clamp((1-openS(t)/1.2));const base=6*sm(f);return Math.max(0,base+(base>1?.07*Math.sin(t*9.1+k*2)+.05*Math.sin(t*23+k):0))};
const accel=t=>{const h=.06,a=path(t-h),b=path(t),c=path(t+h);return Math.hypot(a[0]-2*b[0]+c[0],a[1]-2*b[1]+c[1])/h/h/1000};
function dist(t){const[x,z]=path(t);if(held(t))return 46;const onNest=t>=7.25&&t<13.55;return 46+(onNest?z-Z1:z-Z0)}
const seated=t=>t>=7&&t<13.95,lampOn=t=>t>=8.5&&t<13.95,permit=t=>(t>=1.8&&t<2.8)||(t>=12.6&&t<13.6);
const STEPS=[['Move to tray',0,2],['Close on board',2,2.9],['Move to test station',2.9,7],['Release and test',7,11.6],['Pick up from station',11.6,13.8],['Return to tray',13.8,18.2],['Release board',18.2,21]];
const LIMIT_N=12;
// ---------- robot arm: UR5e link lengths, tool pointing straight down
const BASE_Y=520,ARM={reach:425+392.2,upper:425,fore:392.2};
function armPose(x,y,z){const dx=x,dy=y-BASE_Y,n=Math.hypot(dx,dy),off=133.3,Rr=Math.sqrt(n*n-off*off),th=Math.atan2(dy,dx)+Math.atan2(off,Rr),rw=Rr-99.7,zw=z+99.6,L1=ARM.upper,L2=ARM.fore,s=162.5,h=Math.hypot(rw,zw-s),a1=Math.atan2(zw-s,rw)+Math.acos(clamp((L1*L1+h*h-L2*L2)/(2*L1*h),-1,1));
 return{off,Rr,th,rw,zw,s,h,er:L1*Math.cos(a1),ez:s+L1*Math.sin(a1)}}
export{clamp,sm,seg,lerp,T1,T2,Z0,Z1,path,openS,held,force,accel,dist,seated,lampOn,permit,STEPS,LIMIT_N,BASE_Y,ARM,armPose};
