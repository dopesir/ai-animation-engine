// People for the living ink book: ours. Cartoon people with weight: everything loose hangs on springs (dyn), so hair, head and coat arrive a moment later.
//   person(L.C, 'girl', T, { x, y, s, face, ... })    x, y = the ground between the feet; about 540 tall at s = 1; face 1 looks right, -1 looks left
//     look of a person (always the same): skin, hair: ['bob' | 'bun' | 'short' | 'curly', colour], coat, skirt: colour | trousers: colour, shoes, scarf, glasses: true
//     pose: handN, handF: [x, y] where the near / far hand goes (from the feet, + = the way the person faces, up is minus) . poseN, poseF: 'relaxed' | 'open' | 'point' | 'fist' . lean (radians), hop, walk: phase, tilt (head)
//     mood: 'calm' | 'happy' | 'cross' | 'sad' | 'surprised' | 'sly'   look: [x, y] -1..1 where the eyes go     ink: 0..1 = 0 still a pencil drawing, 1 painted
// Mouth, blinking and the data for the check come by themselves. During a line keep camera and feet still.
const MOOD={calm:[0,0,.05,.35],happy:[-5,-.10,.12,1],cross:[5,.42,.22,-.7],sad:[-3,-.40,.25,-.8],surprised:[-13,-.12,-.05,.0],sly:[1,.22,.38,.8]}; // brow height, brow slant (+ = angry), lid, smile
const ik=(a,b,l1,l2,bend)=>{const d=clamp(dist(a,b),8,l1+l2-.5),t=ang(a,b),k=Math.acos(clamp((l1*l1+d*d-l2*l2)/(2*l1*d),-1,1))*bend,e=add(a,pol(t+k,l1));return[e,add(a,pol(t,d))]};
const HANDS={relaxed:[[.5,.55,20],[.18,.45,24],[-.12,.4,24],[-.42,.4,19]],open:[[.42,.1,26],[.14,.03,30],[-.14,-.03,30],[-.44,-.1,25]],point:[[.02,0,34],[.5,2.3,16],[.2,2.4,16],[-.1,2.4,15]],fist:[[.45,2.2,15],[.18,2.3,16],[-.1,2.3,16],[-.38,2.3,15]]};
function hand(g,p,a,kind,c,flip=1,w=3.6){const F=HANDS[kind]||HANDS.relaxed,T=(x,y)=>add(p,rot([x,y*flip],a)),q=[{q:spl([T(-9,-10),T(8,-13),T(20,-11),T(22,2),T(18,12),T(2,12),T(-9,9)],true,4),c}];
  F.forEach(([sp,cu,l],i)=>{const b=[17,10-i*7],m=add(b,pol(sp*.5,l*.55)),e=add(m,pol(sp*.5+cu,l*.55));q.push({q:tube([T(...b),T(...m),T(...e)],[8.6,8.2,6.6],3),c})});q.push({q:tube([T(-1,9),T(6,19),T(kind==='fist'?18:15,kind==='open'?30:24)],[9.5,9,7],3),c});mass(g,q,w)}
function person(g,who,T,o){const s=o.s??1,f=o.face??1,k=o.ink??1,paper='#fbf5e6',C=c=>mixc(paper,c,k),skin=C(o.skin||'#f0bd95'),coat=C(o.coat||'#d9482b'),hc=C((o.hair||[])[1]||'#4a2a1c'),M=MOOD[o.mood||'calm'],talk=VOICE.mouth(T,who),id=who+':';
  const br=sin(T*2.3+hash(ACT.seed(who))*6),wk=o.walk,lean=o.lean??0,hop=o.hop??0;
  g.save();g.translate(o.x,o.y);g.scale(s*f,s);
  // hip and chest: the body dips when it walks and breathes when it stands
  const hip=[0,-196-hop+(wk!=null?abs(sin(wk))*-9:0)],up=(x,y)=>add(hip,rot([x,y-hip[1]-hop],lean,[0,0])),B=(x,y)=>up(x,y-br*(y<-280?1.6:.4));
  const foot=o0=>{if(wk==null)return[o0,-hop];const a=wk+(o0>0?0:PI);return[cos(a)*46,-max(0,sin(a))*34-hop]},FN=o.footN||foot(-20),FF=o.footF||foot(24);
  const leg=(F,dx,dark)=>{const h=add(hip,[dx,8]),[kn,an]=ik(h,add(F,[0,-14]),91,92,-1),c=mixc(C(o.trousers||'#33415f'),'#14121c',dark*.25*k),fa=F[1]<-6-hop?.35:0,S=(x,y)=>add(an,rot([x,y],fa));mass(g,[{q:tube([h,kn,an],o.skirt?[24,22,19]:[44,36,29]),c:o.skirt?C(o.skin||'#f0bd95'):c}],5);mass(g,[{q:spl([S(-15,-12),S(12,-11),S(30,-1),S(38,9),S(32,15),S(-16,15),S(-19,2)],true,4),c:C(o.shoes||'#5b3426')}],4.6)};
  const shN=B(-34,-318),shF=B(38,-316),sway=5*sin(T*1.7),HN=add(o.handN||[-52+sway,-186],[0,-hop]),HF=add(o.handF||[62-sway,-190],[0,-hop]);
  const arm=(n,S,H,kind,bend,dark)=>{const h=dyn(id+n,H,3.4,.42,.6),[e,w]=ik(S,h,78,76,bend),c=mixc(coat,'#14121c',dark*.18*k),a=ang(e,w);mass(g,[{q:tube([S,e,w],[36,33,30]),c}],5);mass(g,[{q:tube([add(w,pol(a,-7)),add(w,pol(a,4))],[34,33],4),c:C(o.cuff||'#fff3da')}],3.6);hand(g,add(w,pol(a,13)),a,kind||'relaxed',skin,o['flip'+n]??(bend>0?1:-1));return add(w,pol(a,kind==='point'?66:22))};
  const tipF=arm('F',shF,HF,o.poseF,o.bendF??1,1);leg(FF,16,1);leg(FN,-16,0);
  // coat or dress, hem a little late
  const hm=trail(id+'hem',[o.x*f,o.y+hip[1]],0,2.6,.28,26),hx=hm[0]*.6;
  if(o.skirt)mass(g,[{q:spl([B(-50,-226),B(48,-226),add([78+hx,-112-hop],[0,hm[1]*.3]),[30+hx,-100-hop],[-34+hx,-100-hop],[-82+hx,-112-hop]],true,6),c:C(o.skirt)}],5);
  const tq=spl([B(-44,-330),B(0,-345),B(46,-328),B(56,-270),add(B(54,-190),[hx*.4,0]),add(B(0,o.skirt?-184:-160),[hx*.5,0]),add(B(-54,-190),[hx*.4,0]),B(-54,-268)],true,6);mass(g,[{q:tq,c:coat}],5);
  clipq(g,tq,()=>{hatch(g,[B(-60,-300),B(-26,-300),B(-20,-160),B(-60,-160)],1.15,9,2,{seed:3,c:rgba(INK,.42)});pen(g,[B(14,-338),B(20,-260),B(18,-170)],2.6,{seed:4});for(let i=0;i<3;i++)fillq(g,circ(...B(30,-300+i*42),4.6),INK)});
  // head: follows on a spring, turns by moving the face
  const hd=dyn(id+'head',[B(6,-412)[0],B(6,-412)[1]-talk*3],3,.4,.5),ha=lean*.5+(o.tilt||0)+.035*sin(T*1.9)+talk*.03,H=(x,y)=>add(hd,rot([x,y],ha)),lk=dyn(id+'look',o.look||[.4,0],5,.8),tx=10+lk[0]*14,ty=lk[1]*7,hs=trail(id+'hair',[o.x*f+hd[0],o.y+hd[1]],0,2.1,.2,34);
  const kind=(o.hair||['bob'])[0],hg=[hs[0]*.7,hs[1]*.5+sin(T*2.1)*2];mass(g,[{q:tube([B(2,-330),H(0,34)],[34,32]),c:skin}],4);
  if(kind==='bob')mass(g,[{q:spl([H(-78,-34),H(-50,-92),H(10,-104),H(66,-80),H(84,-20),add(H(82,48),hg),add(H(52,66),hg),H(0,40),add(H(-58,72),hg),add(H(-92,54),hg)],true,6),c:mixc(hc,'#14121c',.22*k)}],5);
  if(kind==='bun')mass(g,[{q:circ(...add(H(-52,-100),hg),34),c:hc}],5);
  const ear=x=>{mass(g,[{q:circ(...H(x,6),14,19,ha),c:skin}],4.2);pen(g,[H(x-3,-4),H(x+5,2),H(x-1,12)],2.4,{seed:x|0,ta:.1})};ear(66+tx*.15);
  const face=spl([H(-66,-30),H(-46,-78),H(4,-92),H(56,-76),H(72,-26),H(68,18),H(46,54),H(12,68),H(-24,62),H(-56,34)],true,5);mass(g,[{q:face,c:skin}],5.4);
  clipq(g,face,()=>{hatch(g,[H(-70,10),H(-30,30),H(0,70),H(-60,70)],.9,8,1.8,{seed:8,c:rgba(INK,.34)});for(const d of[-1,1])fillq(g,circ(...H(tx+d*42-(d>0?4:0),24+ty),13,9),rgba('#e2553f',.30*k))});ear(-64+tx*.12);
  // eyes
  const bl=ACT.blink(who,T),dt=dart(T,ACT.seed(who)%9),lid=clamp(max(bl,M[2])),eR=o.mood==='surprised'?1.18:1;
  for(const d of[-1,1]){const w=d>0?.92:1,e=H(tx+d*27,-10+ty),q=circ(...e,15.5*w*eR,20*eR,ha,24);fillq(g,q,'#fffdf4');clipq(g,q,()=>{const p=add(e,rot([(lk[0]+dt[0])*7,(lk[1]+dt[1])*9],ha));fillq(g,circ(...p,8.4,10.4),INK);fillq(g,circ(p[0]+3,p[1]-4,3),'#fffdf4');if(lid>.02)fillq(g,[add(e,rot([-22,-26],ha)),add(e,rot([22,-26],ha)),add(e,rot([22,-21*eR+42*eR*lid+(d>0?1:-1)*M[1]*8],ha)),add(e,rot([-22,-21*eR+42*eR*lid-(d>0?1:-1)*M[1]*8],ha))],skin)});pen(g,q,3.4,{raw:1,closed:1,seed:d+4,under:-.5});
    pen(g,[H(tx+d*42,-42+ty+M[0]-M[1]*15),H(tx+d*27,-48+ty+M[0]-talk*2),H(tx+d*12,-42+ty+M[0]+M[1]*17)],8.5,{seed:d+9,c:mixc(PENCIL,mixc(hc,INK,.4),.3+.7*k),ta:.25,tb:.25,min:.4})}
  if(o.glasses)for(const d of[-1,1])pen(g,circ(...H(tx+d*28,-9+ty),24,24),4,{raw:1,closed:1,seed:d+14});
  pen(g,[H(tx+5,2+ty),H(tx+17,15+ty),H(tx+3,19+ty)],4.4,{seed:12,ta:.2,tb:.2});
  // mouth: closed a line that says how he feels, open a real mouth with teeth and tongue
  const mc=H(tx*1.05+1,40+ty),op=talk>.05?talk:0,wd=(op?23-7*op*abs(sin(T*13)):24)+(M[3]>.8?4:0),Q=(x,y)=>add(mc,rot([x,y],ha));
  if(op){const h=5+24*op,q=spl([Q(-wd,-2),Q(0,-6-op*2),Q(wd,-2),Q(wd*.72,h*.62),Q(0,h),Q(-wd*.72,h*.62)],true,3);fillq(g,q,'#5d1626');clipq(g,q,()=>{fillq(g,circ(...Q(0,h+3),wd*.62,h*.5),'#e8697a');fillq(g,[Q(-wd,-12),Q(wd,-12),Q(wd*.8,1+op*2),Q(-wd*.8,1+op*2)],'#fffdf4')});pen(g,q,4,{raw:1,closed:1,seed:21,under:.4})}
  else pen(g,[Q(-wd*.9,-M[3]*6),Q(0,M[3]*7),Q(wd*.9,-M[3]*7)],5,{seed:22,ta:.2,tb:.2,min:.3});
  // hair in front, with the light left out
  const fr=kind==='curly'?null:spl([H(-74,-6),H(-80,-52),H(-46,-100),H(12,-112),H(66,-88),H(80,-44),add(H(72,-22),[hg[0]*.3,0]),H(56,-58),H(26,-68),add(H(6,-44),[hg[0]*.3,0]),H(-6,-66),H(-34,-52),H(-56,-24)],true,5);
  if(fr){mass(g,[{q:fr,c:hc}],5);clipq(g,fr,()=>{for(let i=0;i<5;i++)pen(g,[H(-60+i*24,-56-14*sin(i)),H(-44+i*24,-84),H(-14+i*20,-100)],2.4,{seed:i+30,c:i===2?mixc(hc,'#ffffff',.5):rgba(INK,.55)})})}
  else mass(g,Array.from({length:13},(_,i)=>({q:circ(...add(H(...add([2,-34],pol(PI*1.02+i*PI*.98/12,72))),[hg[0]*.4*(i%2),hg[1]*.3]),24+4*(i%3)),c:hc})),5);
  if(o.scarf){const a=trail(id+'sc',[o.x*f,o.y+hip[1]],0,1.5,.16,70),b=B(-26,-332);mass(g,[{q:tube([b,add(b,[-34+a[0]*.7,34]),add(b,[-54+a[0]*1.3,86+a[1]*.6])],[26,28,32]),c:C(o.scarf)},{q:tube([B(-38,-338),B(4,-326),B(42,-338)],[30,33,30]),c:C(o.scarf)}],5)}
  const tipN=arm('N',shN,HN,o.poseN,o.bendN??1,0);
  if(!DYN.dry){const P=p=>onScreen(g,...p),m=P(mc),z=s*CAM.z,inside=m[0]>0&&m[0]<W&&m[1]>0&&m[1]<H_();ACT.put(who,{mouth:inside?op:null,mouth_box:inside?[m[0]-34*z,m[1]-14*z,68*z,48*z]:null,height:540*z,head:P(hd),hip:P(hip),hand_left:P(tipN),hand_right:P(tipF),footL:[...P(FN),wk==null&&hop<1?1:0],footR:[...P(FF),wk==null&&hop<1?1:0],blink:bl,cam:[CAM.x,CAM.y,CAM.z,CAM.r].map(v=>v.toFixed(2)).join()})}
  g.restore();const G=p=>[o.x+p[0]*f*s,o.y+p[1]*s];return{near:G(tipN),far:G(tipF),head:G(hd)}}
const H_=()=>1920;
