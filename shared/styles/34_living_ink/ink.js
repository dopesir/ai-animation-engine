// Pen, paper, watercolour and window light, drawn by code.
// From "Finish the Wing" by ChetasLua, https://github.com/ChetasLua/finish-the-wing, MIT licence: styles/licences/finish-the-wing_MIT.txt (keep that file and this line).
// Changed for this engine: tall 1080x1920, 30 pictures a second, only the general parts (no figures, no scenes of that film).
// Layers: L.A watercolour (it soaks into the paper) . L.P ink lines that lie on the paper . L.C painted figures on top . L.M red = wet black ink . L.S sky picture or flying shadow
// ---------- maths, time, noise ----------
const PI=Math.PI,TAU=PI*2,FPS=30;
const clamp=(x,a=0,b=1)=>x<a?a:x>b?b:x,lerp=(a,b,t)=>a+(b-a)*t,inv=(a,b,x)=>clamp((x-a)/(b-a)),sm=t=>t*t*(3-2*t),ss=(a,b,x)=>sm(inv(a,b,x));
const eo=t=>1-(1-t)**3,ei=t=>t*t*t,eo5=t=>1-(1-t)**5,back=t=>1+2.9*(t-1)**3+1.9*(t-1)**2,hyp=Math.hypot,sin=Math.sin,cos=Math.cos,abs=Math.abs,min=Math.min,max=Math.max,floor=Math.floor;
const spring=(t,f=2.4,d=4)=>t<=0?0:1-Math.exp(-d*t)*cos(TAU*f*t),osc=(t,f=3,d=5)=>t<=0?0:Math.exp(-d*t)*sin(TAU*f*t);
const hash=n=>{let x=Math.imul(n|0^0x9e3779b9,0x85ebca6b);x^=x>>>13;x=Math.imul(x,0xc2b2ae35);x^=x>>>16;return(x>>>0)/4294967296};
const rng=s=>{let a=(s*7919+13)|0;return()=>{a=(a+0x6D2B79F5)|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}};
const n1=(x,s=0)=>{const i=floor(x),f=x-i,u=f*f*(3-2*f);return(lerp(hash(i+s*131),hash(i+1+s*131),u)-.5)*2};
const EZ={l:t=>t,s:sm,o:eo,i:ei,b:back,o5:eo5,h:t=>t<1?0:1};
const key=(t,k)=>{if(t<=k[0][0])return k[0][1];for(let i=1;i<k.length;i++)if(t<k[i][0]){const a=k[i-1],b=k[i],u=(EZ[b[2]||'s'])((t-a[0])/(b[0]-a[0]));return Array.isArray(a[1])?a[1].map((v,j)=>lerp(v,b[1][j],u)):lerp(a[1],b[1],u)}return k[k.length-1][1]};
const rot=(p,a,o=[0,0])=>{const c=cos(a),s=sin(a),x=p[0]-o[0],y=p[1]-o[1];return[o[0]+x*c-y*s,o[1]+x*s+y*c]};
const add=(a,b,k=1)=>[a[0]+b[0]*k,a[1]+b[1]*k],mix2=(a,b,t)=>[lerp(a[0],b[0],t),lerp(a[1],b[1],t)],pol=(a,r)=>[cos(a)*r,sin(a)*r],ang=(a,b)=>Math.atan2(b[1]-a[1],b[0]-a[0]),dist=(a,b)=>hyp(a[0]-b[0],a[1]-b[1]);
const hex=c=>[1,3,5].map(i=>parseInt(c.slice(i,i+2),16)),mixc=(a,b,t)=>{const x=hex(a),y=hex(b);return'#'+x.map((v,i)=>Math.round(lerp(v,y[i],clamp(t))).toString(16).padStart(2,'0')).join('')},rgba=(c,a)=>{const h=hex(c);return`rgba(${h[0]},${h[1]},${h[2]},${a})`};
let BOIL=0; // redraw seed, changes every third frame
// ---------- curves ----------
let QL=1; // curve quality: follows zoom and output size so no line ever shows its corners
function spl(p,closed=false,step=7){step/=QL;const n=p.length,q=[];if(n<3&&!closed){const d=dist(p[0],p[1]),m=max(1,Math.ceil(d/step));for(let i=0;i<=m;i++)q.push(mix2(p[0],p[1],i/m));return q}
  const g=i=>closed?p[(i+n)%n]:p[clamp(i,0,n-1)];for(let i=0;i<(closed?n:n-1);i++){const a=g(i-1),b=g(i),c=g(i+1),d=g(i+2),m=max(2,Math.ceil(dist(b,c)/step));for(let k=0;k<m;k++){const t=k/m,t2=t*t,t3=t2*t;q.push([.5*(2*b[0]+(c[0]-a[0])*t+(2*a[0]-5*b[0]+4*c[0]-d[0])*t2+(3*b[0]-a[0]-3*c[0]+d[0])*t3),.5*(2*b[1]+(c[1]-a[1])*t+(2*a[1]-5*b[1]+4*c[1]-d[1])*t2+(3*b[1]-a[1]-3*c[1]+d[1])*t3)])}}
  if(!closed)q.push(p[n-1].slice());return q}
function trace(g,q,closed=true){g.moveTo(q[0][0],q[0][1]);for(let i=1;i<q.length;i++)g.lineTo(q[i][0],q[i][1]);if(closed)g.closePath()}
const fillq=(g,q,c)=>{g.fillStyle=c;g.beginPath();trace(g,q);g.fill()};
function tube(p,w,step=7){const q=spl(p,false,step),n=q.length,l=[],r=[];for(let i=0;i<n;i++){const a=q[max(0,i-1)],b=q[min(n-1,i+1)],d=dist(a,b)||1,nx=-(b[1]-a[1])/d,ny=(b[0]-a[0])/d,t=i/(n-1),k=t*(w.length-1),j=min(floor(k),w.length-2),h=lerp(w[j],w[j+1],k-j)/2;l.push([q[i][0]+nx*h,q[i][1]+ny*h]);r.push([q[i][0]-nx*h,q[i][1]-ny*h])}
  const cap=(c,p0,h)=>{const a=ang(c,p0),o=[],n=Math.ceil(5*QL);for(let k=1;k<n;k++)o.push(add(c,pol(a-PI*k/n,h)));return o};return[...l,...cap(q[n-1],l[n-1],w[w.length-1]/2),...r.reverse(),...cap(q[0],r[n-1],w[0]/2)]}
// ---------- pen ----------
const INK='#1c1822',PENCIL='#6f7690';
function pen(g,p,w,o={}){let q=o.raw?p:spl(p,o.closed,o.step||6);if(o.part){const n=q.length,a=floor(o.part[0]*n),b=Math.ceil(o.part[1]*n);if(b-a<2)return;q=q.slice(a,b)}const n=q.length;if(n<2)return;const s=(o.seed||1)+(o.still?0:BOIL*17),ta=o.ta??.22,tb=o.tb??.3,mn=o.min??.12,J=o.j??.5,l=[],r=[];let L=0;
  for(let i=0;i<n;i++){const a=o.closed?q[(i-1+n)%n]:q[max(0,i-1)],b=o.closed?q[(i+1)%n]:q[min(n-1,i+1)],d=dist(a,b)||1,nx=-(b[1]-a[1])/d,ny=(b[0]-a[0])/d,t=i/(n-1);if(i)L+=dist(q[i],q[i-1]);let pr=1;if(!o.closed){if(ta)pr=min(pr,Math.pow(t/ta,.7));if(tb)pr=min(pr,Math.pow((1-t)/tb,.7))}
    const h=w/2*lerp(mn,1,clamp(pr))*(1+.24*n1(L*.035,s))*(o.under?1+o.under*(ny*(o.cw?1:-1)*.6+.1):1),jx=n1(L*.02+9,s+3)*J,jy=n1(L*.02+4,s+5)*J;l.push([q[i][0]+nx*h+jx,q[i][1]+ny*h+jy]);r.push([q[i][0]-nx*h+jx,q[i][1]-ny*h+jy])}
  g.fillStyle=o.c||INK;g.beginPath();if(o.closed){trace(g,l);trace(g,r.reverse())}else trace(g,[...l,...r.reverse()]);g.fill(o.closed?'evenodd':'nonzero')}
const line=(g,a,b,w,o={})=>pen(g,[a,[lerp(a[0],b[0],.5)+(o.bow||0)*(b[1]-a[1])*.02,lerp(a[1],b[1],.5)-(o.bow||0)*(b[0]-a[0])*.02],b],w,o);
// closed inked shape: flat colour slightly off register, then a thick-and-thin contour
function shape(g,p,c,o={}){const q=o.raw?p:spl(p,true,o.step||7);if(c){g.save();g.translate(o.ox??.8,o.oy??.6);fillq(g,q,c);g.restore()}if(o.w!==0)pen(g,q,o.w||4,{raw:1,closed:1,under:o.under??.7,cw:area(q)>0,seed:o.seed||1,c:o.ink,j:o.j,still:o.still});return q}
const area=q=>{let a=0;for(let i=0,n=q.length;i<n;i++){const b=q[(i+1)%n];a+=q[i][0]*b[1]-b[0]*q[i][1]}return a/2};
// union of parts with one outer contour, heavier on the shadow side
function mass(g,parts,w,c=INK,sx=1.2,sy=1.9){g.save();g.lineJoin='round';g.lineCap='round';g.fillStyle=g.strokeStyle=c;g.lineWidth=w;g.translate(sx,sy);for(const p of parts){g.beginPath();trace(g,p.q);g.fill();g.stroke()}g.translate(-sx*1.35,-sy*1.35);g.lineWidth=w*.72;for(const p of parts){g.beginPath();trace(g,p.q);g.stroke()}g.restore();for(const p of parts)fillq(g,p.q,p.c)}
function clipq(g,q,fn){g.save();g.beginPath();trace(g,q);g.clip();fn();g.restore()}
const circ=(x,y,r,ry=r,a=0,n=0)=>{const q=[],m=n||Math.ceil(max(14,r*.5)*max(1,QL*.9));for(let i=0;i<m;i++){const t=i/m*TAU;q.push(rot([x+cos(t)*r,y+sin(t)*ry],a,[x,y]))}return q};
// parallel hatching inside a polygon
function hatch(g,q,a,gap,w,o={}){let x0=1e9,y0=1e9,x1=-1e9,y1=-1e9;for(const p of q){x0=min(x0,p[0]);y0=min(y0,p[1]);x1=max(x1,p[0]);y1=max(y1,p[1])}const c=[(x0+x1)/2,(y0+y1)/2],R=hyp(x1-x0,y1-y0)/2,r=rng(o.seed||5);clipq(g,q,()=>{for(let d=-R;d<R;d+=gap*(.8+.4*r())){const L=o.len?o.len*(.6+.8*r()):R,m=o.len?(r()*2-1)*R*.8:0,n=pol(a+PI/2,d),u=pol(a,1);if(o.skip&&r()<o.skip)continue;line(g,[c[0]+n[0]+u[0]*(m-L),c[1]+n[1]+u[1]*(m-L)],[c[0]+n[0]+u[0]*(m+L),c[1]+n[1]+u[1]*(m+L)],w*(.6+.7*r()),{seed:d|0,c:o.c,still:1,bow:(r()-.5)*2})}})}
// ---------- letters that fill any shape: polygons in a unit square, bent between two rails ----------
const GL={L:[[[0,0],[.38,0],[.38,.74],[1,.74],[1,1],[0,1]]],F:[[[0,0],[1,0],[1,.23],[.38,.23],[.38,.41],[.88,.41],[.88,.63],[.38,.63],[.38,1],[0,1]]],E:[[[0,0],[1,0],[1,.22],[.38,.22],[.38,.39],[.9,.39],[.9,.6],[.38,.6],[.38,.78],[1,.78],[1,1],[0,1]]],H:[[[0,0],[.35,0],[.35,.38],[.65,.38],[.65,0],[1,0],[1,1],[.65,1],[.65,.61],[.35,.61],[.35,1],[0,1]]],
 W:[[[0,0],[.25,0],[.31,.6],[.41,.14],[.59,.14],[.69,.6],[.75,0],[1,0],[.88,1],[.61,1],[.5,.56],[.39,1],[.12,1]]],U:[[[0,0],[.35,0],[.35,.68],[.42,.76],[.58,.76],[.65,.68],[.65,0],[1,0],[1,.82],[.84,1],[.16,1],[0,.82]]],P:[[[0,0],[.82,0],[1,.14],[1,.52],[.82,.66],[.38,.66],[.38,1],[0,1]],[[.38,.2],[.38,.46],[.64,.46],[.64,.2]]],
 G:[[[.16,0],[1,0],[1,.24],[.42,.24],[.36,.3],[.36,.7],[.42,.77],[.66,.77],[.66,.63],[.52,.63],[.52,.43],[1,.43],[1,1],[.16,1],[0,.86],[0,.14]]],B:[[[0,0],[.8,0],[.97,.12],[.97,.38],[.86,.49],[1,.61],[1,.87],[.84,1],[0,1]],[[.36,.19],[.36,.39],[.62,.39],[.62,.19]],[[.36,.6],[.36,.81],[.64,.81],[.64,.6]]],Y:[[[0,0],[.36,0],[.5,.36],[.64,0],[1,0],[.68,.6],[.68,1],[.32,1],[.32,.6]]]};
function lettersIn(g,word,top,bot,o={}){const n=word.length,gap=o.gap??.018,cut=o.cuts||Array.from({length:n+1},(_,i)=>i/n);[...word].forEach((ch,i)=>{if(o.show&&!o.show(i))return;const a=cut[i]+(i?gap/2:0),b=cut[i+1]-(i<n-1?gap/2:0),vi=o.vin??0;g.fillStyle=typeof o.c==='function'?o.c(i):o.c||INK;g.beginPath();for(const poly of GL[ch]){const m=poly.length,q=[];for(let k=0;k<m;k++){const A=poly[k],B=poly[(k+1)%m],s=max(2,Math.ceil(hyp(A[0]-B[0],A[1]-B[1])*12));for(let j=0;j<s;j++){const u=lerp(a,b,lerp(A[0],B[0],j/s)),v=lerp(vi,1-vi,lerp(A[1],B[1],j/s));q.push(mix2(top(u),bot(u),v))}}trace(g,q)}g.fill('evenodd');if(o.w){g.strokeStyle=o.ink||INK;g.lineWidth=o.w;g.lineJoin='round';g.stroke()}})}
// ---------- handwriting ----------
const HW={f:[[[.5,-1.7],[.3,-1.9],[.12,-1.55],[.12,0]],[[-.12,-1],[.44,-1.04]]],i:[[[0,-1],[.02,-.4],[.06,0]],[[0,-1.42],[.05,-1.4]]],n:[[[0,-1],[.02,0]],[[.02,-.65],[.25,-1],[.5,-.8],[.55,0]]],s:[[[.46,-.85],[.2,-1],[0,-.75],[.25,-.5],[.48,-.25],[.25,0],[-.04,-.16]]],h:[[[0,-1.85],[.02,0]],[[.02,-.6],[.27,-.96],[.5,-.75],[.56,0]]],t:[[[.15,-1.6],[.14,-.25],[.42,0]],[[-.12,-1],[.48,-1.06]]],e:[[[.02,-.48],[.48,-.56],[.38,-.97],[.08,-.86],[0,-.36],[.2,0],[.52,-.16]]],w:[[[0,-1],[.16,0],[.36,-.8],[.56,0],[.76,-1]]],g:[[[.48,-.88],[.15,-1],[0,-.5],[.2,-.06],[.48,-.35],[.52,-1],[.48,.42],[.2,.66],[-.08,.45]]]},HWW={i:.28,f:.5,t:.55,w:.95,' ':.55};
function handStrokes(txt,x,y,h,sl=.12){const S=[];let cx=x;for(const ch of txt){for(const s of HW[ch]||[])S.push(s.map(p=>[cx+(p[0]-p[1]*sl)*h,y+p[1]*h+n1(cx*.02)*h*.08]));cx+=(HWW[ch]??.75)*h}S.end=cx;return S}
function writeOn(g,S,u,w,c,o={}){const L=S.map(s=>{let l=0;for(let i=1;i<s.length;i++)l+=dist(s[i],s[i-1]);return l+26}),T=L.reduce((a,b)=>a+b,0);let d=u*T,tip=S[0][0];for(let i=0;i<S.length;i++){if(d<=0)break;const k=clamp(d/(L[i]-26)),q=spl(S[i],false,3),m=max(2,Math.ceil(q.length*k));pen(g,q.slice(0,m),w,{raw:1,c,ta:.08,tb:.12,min:.5,seed:i,still:o.still??1});tip=q[min(m,q.length)-1];if(d>L[i]-26&&S[i+1])tip=mix2(tip,S[i+1][0],clamp((d-L[i]+26)/26));d-=L[i]}return tip}
// ---------- springs with memory ----------
// Every follower is a damped mass on a spring, stepped six times per drawing. Jump to any second and the
// last 20 drawings are replayed without ink first, so the same time always gives the same frame.
const DYN={f:-99,shot:null,dry:false,s:new Map(),T:0};
function dyn(k,target,hz=3,z=.3,r=0){const n=target.length;let s=DYN.s.get(k);if(!s||s.f<DYN.f-1||s.f>DYN.f){s={f:DYN.f,x:[...target],v:new Array(n).fill(0),t:[...target]};DYN.s.set(k,s);return s.x}if(s.f===DYN.f)return s.x;
  const w=TAU*hz,k1=2*z/w,k2=1/(w*w),k3=r*z/w,N=6,h=1/FPS/N;for(let i=0;i<n;i++){const tv=(target[i]-s.t[i])*FPS;for(let j=1;j<=N;j++){const tg=lerp(s.t[i],target[i],j/N);s.x[i]+=h*s.v[i];s.v[i]+=h*(tg+k3*tv-s.x[i]-k1*s.v[i])/k2}s.t[i]=target[i]}s.f=DYN.f;return s.x}
// how far a hanging thing trails its anchor, seen from the body's own axes
function trail(k,p,a,hz,z,lim=40){const x=dyn(k,p,hz,z),d=rot([x[0]-p[0],x[1]-p[1]],-a),m=hyp(d[0],d[1]);if(m>lim){const q=(lim+(m-lim)*.12)/m;d[0]*=q;d[1]*=q}return d}
const NOP=new Proxy({},{get:(t,k)=>k==='getTransform'?()=>({a:1,b:0}):k==='createLinearGradient'||k==='createRadialGradient'?()=>({addColorStop(){}}):typeof k==='symbol'?undefined:()=>{},set:()=>true});
// blinks and small eye darts, so nobody on the page is ever quite still
const blink=(T,s=0)=>{const c=2.3,i=floor((T+s)/c),u=(T+s)-i*c-hash(i+s*7)*1.6;return u>0&&u<.17?1-abs(u-.085)/.085:0},dart=(T,s=0)=>{const i=floor(T*1.7+s);return[(hash(i)-.5)*.16,(hash(i+40)-.5)*.12]};
// ---------- paper, ink, light: everything the drawings sit on ----------
const RS=1,W=1080,H=1920,AW=1188,AH=2112; // RS 2 draws every line again at 3840 x 2160
const mkc=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;return c};
const CV={A:mkc(AW/2*RS,AH/2*RS),P:mkc(AW*RS,AH*RS),C:mkc(AW*RS,AH*RS),M:mkc(AW/2*RS,AH/2*RS),S:mkc(W*RS,H*RS)},L={};for(const k in CV)L[k]=CV[k].getContext('2d',{willReadFrequently:false});
const HEAD=`#version 300 es
precision highp float;precision highp int;`;
const VS=HEAD+`out vec2 v;void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);v=p;gl_Position=vec4(p*2.-1.,0,1);}`;
const FS=HEAD+`in vec2 v;out vec4 o;
uniform sampler2D tA,tP,tC,tM,tS,tN;
uniform mat3 uH,uG;uniform vec2 uAs;uniform float uLb,uRel,uT,uBo,uDof,uFocus,uLift,uHT,uWetOn,uSky,uGobo,uPk,uDry,uVor;uniform vec2 uSh;
uniform vec4 uR1,uR2;uniform vec3 uKey,uAmb;uniform vec4 uBl,uBl2;uniform vec2 uGo;uniform vec4 uShp,uCurl;uniform float uDeep;
vec4 N(vec2 p){return texture(tN,p);}
float fb(vec2 p){return N(p).a*.55+N(p*2.13+.31).a*.28+N(p*4.7+.7).a*.17;}
float box(vec2 p,vec4 r){vec2 d=max(r.xy-p,p-r.zw);return length(max(d,0.))+min(max(d.x,d.y),0.);}
vec4 tap(sampler2D t,vec2 u,float l){return textureLod(t,u,l);}
vec4 soft(sampler2D t,vec2 u,float l){if(l<.35)return textureLod(t,u,0.);vec4 s=vec4(0);float r=exp2(l)*.62;for(int i=0;i<8;i++){float a=float(i)*2.39996,q=sqrt((float(i)+.5)/8.);s+=textureLod(t,u+vec2(cos(a),sin(a))*q*r/uAs*1.6,max(0.,l-1.2)+uLb);}return s/8.;}
vec3 wood(vec2 p){float pl=floor(p.y/310.);vec2 q=vec2(p.x+pl*733.,p.y);float g=N(vec2(q.x*.00022,q.y*.0046+pl*.37)).a,f=N(vec2(q.x*.0009,q.y*.021)).a,h=N(vec2(q.x*.0021,q.y*.06)).r;
 float ring=sin((g*9.+q.y*.011+f*1.4)*6.);vec3 c=mix(vec3(.185,.088,.052),vec3(.40,.215,.125),smoothstep(-.9,1.,ring)*.55+f*.4);c*=.72+.5*h;float e=abs(fract(p.y/310.)-.5)*310.;c*=mix(.35,1.,smoothstep(154.6,151.,e));float sc=smoothstep(.71,.74,N(vec2(p.x*.0017+p.y*.0009,p.y*.0019-p.x*.0005)).g);c+=sc*.05;return c;}
vec3 paperAt(vec2 p){vec4 a=N(p/760.),b=N(p/233.+.37);float t=a.r*.6+b.r*.4;vec3 c=vec3(.952,.918,.846);c*=1.+(a.a-.5)*.055+(b.g-.5)*.03;c+=(t-.5)*.052;float fib=smoothstep(.80,.9,N(vec2(p.x/900.,p.y/310.)).g);c-=fib*vec3(.035,.045,.06);return c;}
void main(){vec2 fr=vec2(v.x,1.-v.y)*vec2(1080.,1920.);vec3 hh=uH*vec3(fr-vec2(540.,960.),1.);vec2 ar=hh.xy/hh.z;vec3 pgh=uG*vec3(ar,1.);vec2 pg=pgh.xy;
 vec2 au=ar/uAs+.5;float lod=uDof*pow(abs((fr.y-uFocus)/960.),1.35)*4.2;
 // redraw wobble: the whole drawing breathes at 8 drawings a second
 vec2 wb=(N(pg*.0011+vec2(uBo*.137,uBo*.071)).ag-.5)*2.1+(N(pg*.0053+vec2(uBo*.31,.2)).ga-.5)*1.1;vec2 u=au+wb/uAs;
 float d1=box(pg,uR1),d2=box(pg,uR2),dd=min(d1,d2)+ (N(pg/300.).a-.5)*3.;float on=1.-smoothstep(-.8,.8,dd);
 float cf=0.,cs=0.;if(uCurl.z>1.){vec2 cd=normalize(vec2(uCurl.x>(uR1.x+uR1.z)*.5?-1.:1.,uCurl.y>(uR1.y+uR1.w)*.5?-1.:1.)*vec2(1.,.8));float sc=dot(pg-uCurl.xy,cd)+(N(pg/1900.).a-.5)*26.,D=uCurl.z;if(sc<D){on=0.;dd=max(dd,(D-sc)*.35);}else if(sc<D*2.){vec2 mp=pg-cd*2.*(sc-D);if(box(mp,uR1)<0.){cf=1.;cs=(sc-D)/D;}}else if(sc<D*2.7){cs=-(D*2.7-sc)/(D*.7);}}
 vec4 nz=N(pg/410.),nf=N(pg/120.);float tooth=N(pg/233.+.37).r*.5+N(pg/97.).r*.5;
 vec3 pap=paperAt(pg);
 // watercolour: wet edge, pooled rim, granulation
 vec2 wu=u+(vec2(nz.a,N(pg/410.+.5).a)-.5)*13./uAs+(vec2(nf.a,nf.g)-.5)*6./uAs;vec4 w=soft(tA,wu,lod);vec4 wl=textureLod(tA,wu,4.+uLb);float wa=w.a;vec3 wc=w.rgb/max(w.a,.001);
 float rim=clamp((wa-wl.a)*1.5,0.,1.),gran=(tooth-.5)*.75+(nz.a-.5)*.7+(N(pg/150.+.6).b-.5)*.35;float den=wa*(.86+gran*.55+rim*.75);
 vec3 od=-log(clamp(wc,.04,.985));vec3 wash=exp(-od*max(den,0.));
 if(uHT>.001){vec3 cmy=1.-mix(vec3(1),wc,wa);vec3 ht=vec3(1);float per=11.5;for(int i=0;i<3;i++){float an=i==0?.26:i==1?1.31:.785;mat2 m=mat2(cos(an),-sin(an),sin(an),cos(an));vec2 q=m*(pg+float(i)*vec2(2.3,-1.6))/per;float ds=length(fract(q)-.5),c=clamp(cmy[i]*(1.+gran*.25),0.,1.);float r=sqrt(c*.92/3.14159)*1.16;float k=c>.9?1.:clamp((r-ds)/.12+.5,0.,1.)*smoothstep(.02,.07,c);vec3 ink=i==0?vec3(.0,.60,.70):i==1?vec3(.93,.22,.36):vec3(.99,.83,.14);ht*=mix(vec3(1),ink,k*(.93+gran*.2));}wash=mix(wash,ht,uHT);}
 vec3 col=pap*wash;
 // line print: ink sinks into the tooth
 vec4 p=soft(tP,u,lod);float pa=p.a;vec3 pc=p.rgb/max(pa,.001);float bite=clamp(1.06-smoothstep(.62,.92,tooth)*.42*uDry-(1.-smoothstep(.3,.8,pa))*.35*(1.-tooth),0.,1.2);vec3 po=-log(clamp(pc,.07,.99));col*=exp(-po*pa*bite*1.02);col=max(col,vec3(.085,.075,.10)*step(.5,pa)*pa);
 // desk
 vec3 wd=wood(pg)*(1.-.55*exp(-max(dd,0.)/42.))*mix(1.,.35,uDeep*smoothstep(260.,0.,min(abs(d1),abs(d2))));col=mix(wd,col,on);
 // wet black ink
 if(uWetOn>.001){vec2 mu=au+(vec2(fb(pg/2300.+uT*.02),fb(pg/2300.+.4-uT*.02))-.5)*46./uAs+wb*.5/uAs;float m0=textureLod(tM,mu,1.+uLb).r;vec2 e=vec2(3.,0.)/uAs;float hL=textureLod(tM,mu,3.2+uLb).r;vec2 gr=vec2(textureLod(tM,mu+e.xy*3.,3.2+uLb).r-textureLod(tM,mu-e.xy*3.,3.2+uLb).r,textureLod(tM,mu+e.yx*3.,3.2+uLb).r-textureLod(tM,mu-e.yx*3.,3.2+uLb).r);
  float k=smoothstep(.45,.54,m0);vec2 q0=pg+(vec2(textureLod(tN,pg/2600.+uT*.01,4.5).a,textureLod(tN,pg/2600.+.5-uT*.01,4.5).a)-.5)*900.;float n1=clamp((textureLod(tN,vec2(q0.x/3600.,q0.y/1300.)+vec2(uT*.015,0.),4.6).a-.5)*1.5+.5,0.,1.),n2=clamp((textureLod(tN,vec2(q0.x/2900.+.3,q0.y/1000.)-vec2(uT*.02,0.),4.6).a-.5)*1.5+.5,0.,1.);
  vec3 ir=.5+.5*cos(6.283*(n2*1.6+pg.x/5200.+vec3(0.,.33,.67)));vec3 ik=vec3(.036,.031,.052)+vec3(.020,.026,.050)*n1;float g1=smoothstep(.034,.006,abs(fract(n1*5.)-.5)/5.*1.6)*smoothstep(.40,.60,n2),g2=smoothstep(.022,.004,abs(fract(n2*4.)-.5)/4.*1.6)*smoothstep(.46,.62,n1);ik+=g1*mix(vec3(.45,.55,.75),ir,.5)*.46+g2*ir*.34;
  float rimw=smoothstep(.54,.66,m0)*(1.-smoothstep(.66,.90,m0));ik+=rimw*mix(vec3(.42,.50,.72),ir,.35)*.62*smoothstep(-.2,.25,dot(normalize(gr+1e-5),vec2(.45,.9)));
  float sh=smoothstep(.16,.5,textureLod(tM,mu+vec2(-8.,-11.)/uAs,3.+uLb).r);col*=mix(1.,.62,sh*(1.-k)*on);
  // chromatography: water opens black into every colour it was made of
  for(int i=0;i<2;i++){vec4 B=i==0?uBl:uBl2;if(B.z>1.){vec2 q=pg-B.xy;float an=atan(q.y,q.x);float n=fb(vec2(an*.35+B.x*.01,.2+B.z*.0002))*.46+fb(pg/620.)*.6+N(vec2(an*1.9,.6)).a*.16;float r=length(q)/B.z/(.45+n);float in1=1.-smoothstep(.93,1.0,r);vec3 c=vec3(.99,.93,.66);c=mix(c,vec3(.99,.76,.16),smoothstep(.10,.30,r));c=mix(c,vec3(.97,.42,.24),smoothstep(.30,.46,r));c=mix(c,vec3(.90,.22,.52),smoothstep(.44,.60,r));c=mix(c,vec3(.43,.29,.80),smoothstep(.58,.72,r));c=mix(c,vec3(.08,.56,.82),smoothstep(.70,.86,r));c=mix(c,vec3(.03,.22,.45),smoothstep(.86,1.,r));
    float fe=N(vec2(an*2.6,r*.35)).a;c*=.86+.30*fe+(tooth-.5)*.22;c=mix(c,pap,.10+.25*smoothstep(.55,.8,fe)*(1.-r));ik=mix(ik,c,in1*B.w);}}
  col=mix(col,ik,k);}
 if(cf>.5){vec3 bk=paperAt(pg*1.07+300.)*mix(.70,1.06,smoothstep(0.,.45,cs))*mix(1.,.86,smoothstep(.6,1.,cs));col=bk;}else if(cs<0.)col*=1.+.42*cs*on;
 // sky painting revealed through brush marks
 float sk=0.;if(uSky>.001){vec4 m=textureLod(tM,au+(nz.ag-.5)*22./uAs,1.+uLb);sk=smoothstep(.36,.6,m.g+(N(pg/90.).b-.5)*.22);if(uSky>1.5)sk=1.;vec2 su=fr/vec2(1080.,1920.);vec3 s=texture(tS,su).rgb;s*=s;s=sqrt(s);vec4 g1=N(fr/610.),g2=N(fr/170.+.3);s*=1.+(g1.b-.5)*.10+(g2.b-.5)*.07+(g2.r-.5)*.045;s+=(g1.g-.5)*vec3(.035,.008,-.035);col=mix(col,s,sk);}
 // a drawing that has left the page throws a shadow
 if(uLift>.01){vec2 so=uSh*uLift/uAs;float s=0.;for(int i=0;i<6;i++){float a=float(i)*2.4;s+=textureLod(tC,u+so+vec2(cos(a),sin(a))*uLift*.16/uAs,clamp(log2(uLift*.18+1.),0.,5.)+uLb).a;}col*=1.-.52*s/6.*(1.-sk);}
 // painted cel
 vec4 c=soft(tC,u,lod*.8);if(c.a>.002){vec3 cc=c.rgb/c.a;float lum=dot(cc,vec3(.3,.6,.1)),pt=smoothstep(.12,.3,lum);vec4 g1=N(pg/330.+.2),g2=N(pg/110.);float m=((g1.b-.5)*.15+(g2.b-.5)*.10+(g2.r-.5)*.085)*pt*uPk;cc*=1.+m;cc+=vec3(.5,.1,-.45)*(g1.g-.5)*.075*pt;float cr=c.a;if(lum<.2)cr*=1.-smoothstep(.78,.95,tooth)*.30*uDry*(1.-sk);col=mix(col,cc,cr);}
 // window light falling over the sheet
 vec2 gq=(pg-uGo)/1500.;gq=mat2(.94,-.34,.34,.94)*gq;float px=abs(fract(gq.x*1.6)-.5),py=abs(fract(gq.y*1.05+.2)-.5);float win=smoothstep(.485,.41,px)*smoothstep(.49,.435,py);float lf=smoothstep(.38,.62,fb(gq*.55+vec2(uT*.008,uT*.004))+.12*fb(gq*1.4-uT*.01));float gb=win*mix(.55,1.,lf);
 vec3 li=mix(uKey,mix(uAmb,uKey*1.10,gb),uGobo);float rel=(N(pg/233.+.37+vec2(.0035,.0045)).r-N(pg/233.+.37).r);li*=1.+rel*uRel*(1.-sk);if(sk<1.)col*=mix(li,vec3(1),sk);
 // flying shadow on the desk
 if(uShp.z>0.){vec2 q=(pg-uShp.xy)/uShp.z;float s=0.;for(int i=0;i<10;i++){float a=float(i)*2.4,r=sqrt(float(i)/10.)*.02;vec2 z=q+vec2(cos(a),sin(a))*r;if(abs(z.x)<.5&&abs(z.y)<.5)s+=textureLod(tS,vec2(z.x*.5625+.5,z.y+.5),2.+uLb).r;}col*=1.-.60*s/10.*uShp.w;}
 o=vec4(col,1);}`;
const FP=HEAD+`in vec2 v;out vec4 o;uniform sampler2D t,tN;uniform float uT,uHal,uVig,uGr,uCa,uFl,uSat,uImp,uImpN,uLb;uniform vec3 uFlc,uTint;
void main(){vec2 c=v-.5;float r2=dot(c,c);vec2 ca=c*r2*uCa;vec3 k;k.r=texture(t,v+ca).r;k.g=texture(t,v).g;k.b=texture(t,v-ca).b;vec3 h=vec3(0);for(int i=0;i<3;i++){float l=3.+float(i)*1.5;vec3 b=textureLod(t,v,l+uLb).rgb;h+=max(b-.80,0.)*vec3(1.,.74,.50);}k+=h*uHal;k*=uTint;float lu=dot(k,vec3(.3,.59,.11));k=mix(vec3(lu),k,uSat);k*=1.-uVig*smoothstep(.12,.62,r2*1.25);k=k*1.02+vec3(.010,.008,.014)*(1.-lu);vec3 hi=.80+(1.-exp(-(k-.80)/.19))*.185;k=mix(k,hi,step(.80,k));float g;g=(texture(tN,v*vec2(3.1,1.75)+vec2(fract(uT*7.13),fract(uT*3.77))).r-.5)+(texture(tN,v*vec2(7.7,4.3)+vec2(fract(uT*2.3),fract(uT*9.1))).r-.5)*.6;k+=g*uGr*clamp(1.12-.95*pow(lu,1.5),.15,1.1);if(uImp>.5){float q=dot(texture(t,v).rgb,vec3(.3,.59,.11)),e=smoothstep(.40,.47,q+(texture(tN,v*vec2(5.3,3.)).b-.5)*.20);vec3 hot=texture(t,v).rgb;float rd=smoothstep(.16,.30,hot.r-max(hot.g,hot.b));vec3 a=mix(vec3(.09,.07,.11),vec3(.965,.93,.85),uImpN>.5?1.-e:e);k=mix(a,vec3(.90,.18,.12),rd);k+=g*uGr;}k=mix(k,uFlc,uFl*(1.-uImp));o=vec4(k,1);}`;
let GLC,G={};
function initGL(cv){const gl=GLC=cv.getContext('webgl2',{antialias:false,alpha:false,preserveDrawingBuffer:true});if(!gl)throw new Error('This film needs WebGL2');gl.getExtension('EXT_color_buffer_float');
  const prog=fs=>{const p=gl.createProgram();for(const [t,s] of [[gl.VERTEX_SHADER,VS],[gl.FRAGMENT_SHADER,fs]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw new Error(gl.getShaderInfoLog(h));gl.attachShader(p,h)}gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error(gl.getProgramInfoLog(p));const u={},n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);for(let i=0;i<n;i++){const a=gl.getActiveUniform(p,i);u[a.name]=[gl.getUniformLocation(p,a.name),a.type]}return{p,u}};
  G.main=prog(FS);G.post=prog(FP);G.vao=gl.createVertexArray();gl.bindVertexArray(G.vao);
  const tex=(w,h,wrap)=>{const t=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,t);gl.texStorage2D(gl.TEXTURE_2D,Math.floor(Math.log2(max(w,h)))+1,gl.RGBA8,w,h);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,wrap);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,wrap);return t};
  G.t={};for(const k in CV)G.t[k]=tex(CV[k].width,CV[k].height,gl.CLAMP_TO_EDGE);G.n=tex(1024,1024,gl.REPEAT);gl.bindTexture(gl.TEXTURE_2D,G.n);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,1024,1024,gl.RGBA,gl.UNSIGNED_BYTE,noiseTex(1024));gl.generateMipmap(gl.TEXTURE_2D);
  G.ft=tex(W*RS,H*RS,gl.CLAMP_TO_EDGE);G.fb=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,G.fb);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,G.ft,0)}
// R paper tooth, G long mottle, B flat-brush dabs, A soft cloud noise. All tile.
function noiseTex(n){const o=new Uint8Array(n*n*4),lat=(per,seed)=>{const a=new Float32Array(per*per);const r=rng(seed);for(let i=0;i<a.length;i++)a[i]=r();return(x,y)=>{const fx=x*per/n,fy=y*per/n,i=floor(fx),j=floor(fy),u=fx-i,v=fy-j,s=u*u*(3-2*u),t=v*v*(3-2*v),A=(i%per),B=(i+1)%per,C=(j%per)*per,D=((j+1)%per)*per;return lerp(lerp(a[A+C],a[B+C],s),lerp(a[A+D],a[B+D],s),t)}};
  const c=[8,16,32,64,128].map((p,i)=>lat(p,i+3)),t=[180,340,512].map((p,i)=>lat(p,i+20)),m=[24,60,140].map((p,i)=>lat(p,i+40));const dab=new Float32Array(n*n).fill(.5),r=rng(77);
  for(let k=0;k<2600;k++){const a=r()*PI,hx=26+r()*70,hy=8+r()*22,cx=r()*n,cy=r()*n,ca=cos(a),sa=sin(a),val=r(),op=.25+.4*r(),R=Math.ceil(hx+hy);for(let y=-R;y<=R;y+=1)for(let x=-R;x<=R;x+=1){const u=abs(x*ca+y*sa)/hx,v=abs(-x*sa+y*ca)/hy;if(u>1||v>1)continue;const e=min((1-u)*hx/7,(1-v)*hy/4,1)*op,i=((cy+y+n*2)%n|0)*n+((cx+x+n*2)%n|0);dab[i]+=(val-dab[i])*e}}
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){const i=(y*n+x)*4;o[i]=255*clamp((t[0](x,y)*.42+t[1](x,y)*.36+t[2](x,y)*.22-.5)*1.5+.5);o[i+1]=255*clamp((m[0](x,y)*.5+m[1](x,y)*.3+m[2](x,y)*.2-.5)*1.5+.5);o[i+2]=255*dab[y*n+x];o[i+3]=255*clamp((c[0](x,y)*.42+c[1](x,y)*.27+c[2](x,y)*.16+c[3](x,y)*.09+c[4](x,y)*.06-.5)*1.7+.5)}return o}
const setU=(pr,o)=>{const gl=GLC;for(const k in o){const u=pr.u[k];if(!u)continue;const v=o[k];switch(u[1]){case gl.FLOAT:gl.uniform1f(u[0],v);break;case gl.FLOAT_VEC2:gl.uniform2fv(u[0],v);break;case gl.FLOAT_VEC3:gl.uniform3fv(u[0],v);break;case gl.FLOAT_VEC4:gl.uniform4fv(u[0],v);break;case gl.FLOAT_MAT3:gl.uniformMatrix3fv(u[0],true,v);break;default:gl.uniform1i(u[0],v)}}};
// ---------- camera: a flat look at the page, plus a tilt ----------
let CAM,U;
function cam(c){c={x:0,y:0,z:1,r:0,tx:0,ty:0,ov:1.06,...c};CAM=c;QL=clamp(.8*RS*c.z,1,4);const asx=W*c.ov,asy=H*c.ov;c.k=AW/asx;for(const k of 'APCM'){const g=L[k],d=(k==='A'||k==='M')?.5:1;g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';g.clearRect(0,0,AW*RS,AH*RS);g.setTransform(d*c.k*RS,0,0,d*c.k*RS,d*AW/2*RS,d*AH/2*RS);g.rotate(-c.r);g.scale(c.z,c.z);g.translate(-c.x,-c.y)}
  const f=1750,s=sin(c.tx),q=cos(c.tx),s2=sin(c.ty),q2=cos(c.ty),A=[f*q,0,0,0,f,0,0,s,f*q],B=[f,0,0,0,f*q2,0,s2,0,f*q2];const M=mul(A,B),cr=cos(c.r)/c.z,sr=sin(c.r)/c.z;
  U={uLb:RS>1?1:0,uCurl:[0,0,0,0],uH:M,uG:[cr,-sr,c.x,sr,cr,c.y,0,0,1],uAs:[asx,asy],uDof:0,uFocus:960,uLift:0,uSh:[14,18],uHT:0,uWetOn:0,uSky:0,uGobo:.8,uPk:1,uDry:1,uRel:.34/Math.pow(c.z,.9),uR1:[-1e5,-1e5,1e5,1e5],uR2:[1e6,1e6,1e6,1e6],uKey:[.985,.955,.90],uAmb:[.74,.745,.81],uBl:[0,0,0,0],uBl2:[0,0,0,0],uGo:[0,0],uShp:[0,0,0,0],uDeep:0,uHal:.26,uVig:.34,uGr:.055,uCa:.006,uFl:0,uSat:1.04,uFlc:[1,.98,.93],uTint:[1,1,1]}}
const mul=(a,b)=>{const o=[];for(let i=0;i<3;i++)for(let j=0;j<3;j++)o.push(a[i*3]*b[j]+a[i*3+1]*b[3+j]+a[i*3+2]*b[6+j]);return o};
function present(t){const gl=GLC;gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);const need={A:1,P:1,C:1,M:U.uWetOn>0||U.uSky>0,S:U.uSky>0||U.uShp[2]>0||0};let i=0;for(const k in CV){gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,G.t[k]);if(need[k]){gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,gl.RGBA,gl.UNSIGNED_BYTE,CV[k]);gl.generateMipmap(gl.TEXTURE_2D)}i++}
  gl.activeTexture(gl.TEXTURE5);gl.bindTexture(gl.TEXTURE_2D,G.n);gl.useProgram(G.main.p);setU(G.main,{...U,tA:0,tP:1,tC:2,tM:3,tS:4,tN:5,uT:t,uBo:BOIL});gl.bindFramebuffer(gl.FRAMEBUFFER,G.fb);gl.viewport(0,0,W*RS,H*RS);gl.drawArrays(gl.TRIANGLES,0,3);
  gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,G.ft);gl.generateMipmap(gl.TEXTURE_2D);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.useProgram(G.post.p);setU(G.post,{...U,t:0,tN:5,uT:t});gl.drawArrays(gl.TRIANGLES,0,3)}
// ---------- pieces of the world, inked once and kept ----------
const cache=(x,y,w,h,k,fn)=>{let c;k*=RS;return(g,ox=0,oy=0)=>{if(DYN.dry)return;if(!c){c=mkc(Math.ceil(w*k),Math.ceil(h*k));const q=c.getContext('2d');q.scale(k,k);q.translate(-x,-y);const b=BOIL,ql=QL;BOIL=0;QL=1.5*RS;fn(q);BOIL=b;QL=ql}g.drawImage(c,x+ox,y+oy,w,h)}};
const cloudLine=(g,x,y,s,seed=1,c=INK)=>{const r=rng(seed),n=6;let p=[x-s*1.1,y];for(let i=0;i<n;i++){const q=[x-s*1.1+(i+1)*s*2.2/n,y-sin((i+1)/n*PI)*s*(.42+.2*r())+ (i===n-1?0:0)];const o=pol(ang(p,q)-PI/2,dist(p,q)*.40);pen(g,[p,add(add(p,o,.75),mix2(p,q,.04),0),add(mix2(p,q,.30),o),add(mix2(p,q,.70),o),add(q,o,.75),q],4.2,{seed:i+seed,ta:.15,tb:.15,min:.35,c,still:1});p=q}line(g,[x-s*1.2,y+4],[x+s*.5,y+2],3.4,{seed,c,still:1});line(g,[x-s*.2,y+18],[x+s*.8,y+16],2.2,{seed:seed+1,c,still:1});for(let i=0;i<5;i++)line(g,[x-s*.5+i*s*.22,y-s*.12],[x-s*.42+i*s*.22,y-s*.02],1.8,{c,still:1,seed:i})};
const tuft=(g,x,y,s=1,seed=1)=>{const r=rng(seed);for(let i=0;i<5;i++){const a=-PI/2+(i-2)*.28+(r()-.5)*.2;pen(g,[[x+i*3*s-6*s,y],[x+i*3*s-6*s+cos(a)*9*s,y+sin(a)*11*s],[x+i*3*s-6*s+cos(a)*(18+6*r())*s+3,y+sin(a)*(20+8*r())*s]],3.2*s,{seed:seed+i,ta:0,tb:.9,still:1})}};
const treeInk=(g,x,y,s,seed)=>{const r=rng(seed);pen(g,[[x-9*s,y],[x-5*s,y-46*s],[x-8*s,y-92*s]],4.6,{seed,ta:.02,tb:.2,still:1});pen(g,[[x+10*s,y],[x+5*s,y-46*s],[x+9*s,y-92*s]],5.4,{seed:seed+1,ta:.02,tb:.2,still:1});for(let i=0;i<3;i++)line(g,[x-3*s,y-20*s-i*20*s],[x+5*s,y-26*s-i*20*s],2,{seed:i,still:1});const n=7,c=[x,y-138*s];for(let i=0;i<n;i++){const a=i/n*TAU,b=(i+1)/n*TAU,R=62*s*(.9+.2*r()),p=[c[0]+cos(a)*62*s,c[1]+sin(a)*56*s],q=[c[0]+cos(b)*62*s,c[1]+sin(b)*56*s];const o=pol((a+b)/2,(19+7*r())*s);pen(g,[p,add(p,o,.72),add(mix2(p,q,.28),o),add(mix2(p,q,.72),o),add(q,o,.72),q],4.6,{seed:seed+i,ta:.12,tb:.12,min:.4,still:1})}for(let i=0;i<15;i++){const a=r()*1.9-.1,d=20+r()*34,p=[c[0]+cos(a)*d*s*1.2,c[1]+sin(a)*d*s];pen(g,[p,add(p,[6*s,6*s]),add(p,[14*s,2*s])],2.4,{seed:i+seed,still:1})}};
const treeWash=(g,x,y,s,c)=>{g.fillStyle=c;g.beginPath();trace(g,spl(circ(x+5,y-136*s,74*s,68*s,0,14),true));g.fill();g.fillStyle='#b98a5a';g.fillRect(x-7*s,y-92*s,14*s,92*s)};
const houseInk=(g,x,y,s,seed)=>{const P=(a,b)=>[x+a*s,y+b*s],W=(a,b,w=4.4)=>line(g,P(...a),P(...b),w,{ta:.03,tb:.04,min:.6,still:1,seed:seed+a[0]+b[1]});W([-60,0],[-60,-70]);W([60,0],[60,-70],5.4);W([-74,-64],[0,-122],5);W([0,-122],[76,-62],5.6);W([-60,0],[60,0]);W([-14,0],[-14,-38]);W([-14,-38],[10,-38]);W([10,-38],[10,0]);for(const q of [[-46,-52],[26,-52]]){W(q,[q[0]+22,q[1]],3.4);W([q[0]+22,q[1]],[q[0]+22,q[1]+20],3.4);W([q[0]+22,q[1]+20],[q[0],q[1]+20],3.4);W([q[0],q[1]+20],q,3.4);W([q[0]+11,q[1]],[q[0]+11,q[1]+20],2)}W([30,-100],[30,-128]);W([30,-128],[46,-128]);W([46,-128],[46,-88]);for(let i=0;i<9;i++)W([4+i*7,-112+i*6.2],[-6+i*7.4,-100+i*5.2],2);pen(g,[P(38,-134),P(30,-152),P(46,-166),P(36,-186)],3.4,{seed,ta:.05,tb:.6,still:1})};
const houseWash=(g,x,y,s,c)=>{fillq(g,[[x-58*s,y],[x-58*s,y-66*s],[x,y-110*s],[x+58*s,y-66*s],[x+58*s,y]],'#fbe3b4');fillq(g,[[x-76*s,y-62*s],[x,y-124*s],[x+78*s,y-60*s],[x+60*s,y-62*s],[x,y-106*s],[x-58*s,y-62*s]],c)};
const gull=(g,x,y,s,ph,w=4.5)=>{const u=sin(ph),a=-.5-u*.55;for(const d of [-1,1])pen(g,[[x,y],[x+d*20*s,y-16*s+a*16*s],[x+d*44*s,y-6*s+u*20*s]],w*s,{ta:.02,tb:.6,seed:d+3});pen(g,[[x-5*s,y+2*s],[x+4*s,y+3*s],[x+13*s,y]],w*1.1*s,{seed:4})};
function fish(g,x,y,a,s,c,seed=1){g.save();g.translate(x,y);g.rotate(a);g.scale(s,s);const q=spl([[34,0],[18,-13],[-6,-12],[-24,-3],[-42,-15],[-38,0],[-43,15],[-24,4],[-6,12],[18,12]],true,5);mass(g,[{q,c}],4);clipq(g,q,()=>{fillq(g,[[-50,4],[40,3],[40,20],[-50,20]],mixc(c,'#ffffff',.55));for(let i=0;i<3;i++)pen(g,[[2-i*9,-9],[6-i*9,0],[2-i*9,8]],2,{seed:i})});fillq(g,circ(20,-3,5),'#fff');fillq(g,circ(21.5,-3,2.8),INK);g.restore()}
const bead=(g,x,y,r,sq=1)=>{const q=spl(circ(x,y,r/sq,r*sq,0,16),true,4);mass(g,[{q,c:'#15121d'}],3);clipq(g,q,()=>{fillq(g,circ(x+r*.3,y+r*.45*sq,r*.75,r*.5),'#262340');for(const [i,c] of ['#1fb6cc','#e0409a','#f7c93d'].entries())pen(g,[[x-r*.5+i*4,y+r*(.52+.12*i)],[x+r*.1,y+r*(.74+.09*i)],[x+r*.7,y+r*(.36+.1*i)]],2.6,{c,seed:i});fillq(g,circ(x-r*.34,y-r*.4*sq,r*.26,r*.17,-.6),'#f4f6ff');fillq(g,circ(x-r*.02,y-r*.62*sq,r*.09),'#f4f6ff')})};
const speed=(g,cx,cy,w,h,v,t,o={})=>{const n=o.n||26;for(let i=0;i<n;i++){const s=i*13+(o.seed||0),d=.6+hash(s)*1.2,L=(160+hash(s+1)*420)*v,x=cx+w/2-((t*2600*d*v+hash(s+2)*w*2)%(w+L*2))+L,y=cy+(hash(s+3)-.5)*h;if(o.gap&&abs(y-o.gap[0])<o.gap[1])continue;line(g,[x,y],[x+L,y+(o.sl||0)*L],(1.5+hash(s+4)*4.5),{c:o.c||INK,ta:.5,tb:.2,seed:i})}};
const rays=(g,x,y,R,n,c,rot0=0,w=.5)=>{g.fillStyle=c;for(let i=0;i<n;i++){const a=rot0+i*TAU/n,b=a+TAU/n*w*(.8+.4*hash(i));g.beginPath();g.moveTo(x,y);g.lineTo(x+cos(a)*R,y+sin(a)*R);g.lineTo(x+cos(b)*R,y+sin(b)*R);g.closePath();g.fill()}};
const burst=(g,x,y,t,n,R,o={})=>{for(let i=0;i<n;i++){const a=(o.a0??0)+(o.da??TAU)*(i+.5*hash(i+(o.seed||0)))/n,d=R*(.4+.9*hash(i*3+1))*eo(clamp(t/(o.T||.5))),k=clamp(1-t/(o.T||.5));if(k<=0)continue;const p=[x+cos(a)*d,y+sin(a)*d+(o.g||0)*t*t];if(o.dot)fillq(g,circ(p[0],p[1],(o.w||9)*k*(.5+hash(i+9)),0||undefined),typeof o.c==='function'?o.c(i):o.c||INK);else line(g,p,add(p,pol(a,(o.L||50)*k)),(o.w||7)*k,{c:typeof o.c==='function'?o.c(i):o.c,seed:i})}};
const splatShape=(x,y,r,seed,n=15,sp=.5)=>{const q=[],R=rng(seed);for(let i=0;i<n*2;i++){const a=i/(n*2)*TAU,k=i%2?(1+sp*R()*1.5):.74+.16*R();q.push([x+cos(a)*r*k,y+sin(a)*r*k*.86])}return spl(q,true,6)};
const panelBox=(g,r,w=7,o={})=>{const[a,b,c,d]=r,p=[[a,b],[c,b],[c,d],[a,d]];for(let i=0;i<4;i++){if(o.skip===i)continue;line(g,p[i],p[(i+1)%4],w,{ta:.008,tb:.01,min:.7,seed:i+31,j:1.3,still:o.still??0,bow:hash(i)-.5})}};
// ---------- one picture for second t: ours, for shared/any_style.py ----------
const SHOTS=[],shot=(a,b,fn)=>SHOTS.push({a,b,fn});                                          // shot(from, to, (t inside the shot, T in the film) => {...}): first cam({...}), then draw
function frame(t){const f=Math.round(t*FPS),s=SHOTS.find(s=>f/FPS<s.b-1e-6)||SHOTS[SHOTS.length-1],draw=i=>{DYN.f=i;DYN.T=i/FPS;BOIL=floor(i/4);s.fn(i/FPS-s.a,i/FPS)};
  if(s!==DYN.shot||(f!==DYN.f+1&&f!==DYN.f)){DYN.shot=s;DYN.s.clear();const keep={...L};DYN.dry=true;for(const k in L)L[k]=NOP;for(let i=max(Math.ceil(s.a*FPS-1e-4),f-20);i<f;i++)draw(i);Object.assign(L,keep);DYN.dry=false}
  draw(f);present(f/FPS)}
const onScreen=(g,x,y)=>{const m=g.getTransform();return[W/2+(m.a*x+m.c*y+m.e-AW/2)/CAM.k,H/2+(m.b*x+m.d*y+m.f-AH/2)/CAM.k]};
