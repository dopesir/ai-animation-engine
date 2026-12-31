// The things of this style: hands, plants, cloth, letter, boat, river, moon, birds, captions. Sheet = W x H = 720 x 1280 (drawn 1.5 times as big).
// Hands and plants: ChetasLua (MIT), made for tall pictures. All others are ours. alpha 0..1 lets a thing fade like a wash; grow 0..1 lets a plant grow.
//   sky(mood, alpha)                       'dusk' | 'dawn' | 'sea' | 'rose' | 'night'       the wet background, first of all
//   parsley, sage, rosemary, thyme (g, x, y, scale, turn, grow, alpha, t, boil, seed)      four plants for the corners. The root is at x, y
//   handLeft(g, x, y, lift, alpha, boil)   handRight(g, x, y, open 0..1, alpha, boil) -> {x, y} of the finger tips    a hand comes from the left / right edge; x, y = the palm. Bigger: g.scale around it
//   sheer(points, alpha, folds)            thin cloth: closed outline + fold lines          drawingLine(points, u)    a thread or a pencil line that grows, with chalk dust
//   letterSheet(x, y, w, turn, written, alpha)      paperBoat(x, y, size, turn, alpha, { wet: true })   wet = it swims, the water covers its lower edge
//   hills(y, colour, alpha, seed)          river(y, t, alpha, colour)     moon(x, y, r, alpha)     birds(x, y, t, n, alpha)     driftingLeaves(g, t, alpha, wind, count, seed)
//   captions(t)                            the sentence in pencil grey; the word that is spoken is black
'use strict';
const E=window.ArtEngine,P=E.PALETTE,W=720,H=1280,clamp=E.clamp,lerp=E.lerp,smoothstep=E.smoothstep,ss=smoothstep;
let G=null,BO=0;                                                   // the canvas and the boil of this picture: set in page()
const pencil=(p,o)=>E.pencilStroke(G,p,{medium:'graphite',boil:BO,...o}),chalk=(p,o)=>E.chalkHighlight(G,p,{boil:BO,...o});
const page=(g,t)=>{G=g;BO=E.boilIndex(t);g.setTransform(1.5,0,0,1.5,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';E.drawPaperBackdrop(g,W,H)};
const finishPage=()=>{E.applyPaperToothOverlay(G,W,H,.30);E.drawSketchFrame(G,W,H,BO,.2)};
const SKIES={dusk:[[P.indigo,.42],[P.duskViolet,.28],[P.sepia,.20],[P.rawUmber,.26]],dawn:[[P.seaMist,.30],[P.roseDust,.26],[P.amberGlow,.26],[P.ochre,.18]],sea:[[P.prussian,.40],[P.slateTeal,.30],[P.seaMist,.24],[P.indigoMid,.34]],rose:[[P.duskViolet,.26],[P.roseDust,.32],[P.candleCore,.24],[P.roseRust,.18]],night:[[P.indigoDeep,.72],[P.indigo,.56],[P.duskViolet,.38],[P.indigoMid,.44]]};
function sky(mood='dusk',alpha=1,seed=1){const c=SKIES[mood];E.atmosphericSkyWash(G,W,H,c.map((q,i)=>[[0,.36,.68,1][i],q[0],q[1]]),{alpha,clouds:[{x:130,y:250,rx:300,ry:250,color:c[0][0],alpha:.26,seed:seed*7+1},{x:610,y:360,rx:280,ry:260,color:c[1][0],alpha:.24,seed:seed*7+2},{x:350,y:640,rx:330,ry:330,color:P.candleCore,alpha:.34,multiply:false,seed:seed*7+3},{x:160,y:1020,rx:320,ry:220,color:c[3][0],alpha:.18,seed:seed*7+4}]})}
const wash=(p,c,a,o={})=>{E.paintOpaqueUndercoat(G,p,a*(o.under??.85),o.base||P.paperLight,o.smooth);E.watercolorPolygon(G,p,c,{alpha:a*(o.k??.5),gradColor:o.to||c,smooth:o.smooth!==false,multiply:o.multiply})};
function sheer(p,a,folds=[],o={}){wash(p,o.colour||P.linenMid,a,{under:o.under??.62,base:P.chalk,to:o.to||P.indigo,k:.28});folds.forEach((f,i)=>{E.dryBrushStreak(G,f,14,P.indigo,a*.15,(o.seed||40)+i*7,BO);pencil(f,{color:P.graphiteSoft,width:1.05,alpha:a*.42,seed:(o.seed||40)+i*5});chalk(f.map(q=>[q[0]+9,q[1]-4]),{width:2.5,alpha:a*.62,seed:(o.seed||60)+i*5})});pencil([...p,p[0]],{color:P.graphiteSoft,width:1.1,alpha:a*.42,seed:(o.seed||40)+90,ghost:.14})}
function drawingLine(p,u,a=1,o={}){chalk(p,{color:o.colour||P.chalk,width:o.width||2.4,alpha:a*.94,seed:91,progress:u});pencil(p,{medium:'ink',color:o.core||P.candleCore,width:.9,alpha:a*.7,seed:92,progress:u});const s=E.sampleSpline(p,14,false),r=E.mulberry32(95);for(let i=2;i<s.length*u;i+=2){G.fillStyle=E.rgba(P.chalk,a*.7);G.beginPath();G.arc(s[i].x+(r()-.5)*22,s[i].y-r()*20,1+r()*1.8,0,7);G.fill()}}
function letterSheet(x,y,w,turn,written,a=1){const h=w*1.32,T=(u,v)=>{const c=Math.cos(turn),s=Math.sin(turn),X=(u-.5)*w,Y=(v-.5)*h;return[x+X*c-Y*s,y+X*s+Y*c]},q=[T(0,0),T(.5,-.012),T(1,.01),T(1.012,.5),T(.99,1),T(.5,1.012),T(.01,.99),T(-.01,.5)];E.charcoalTone(G,x+16,y+22,w*.6,h*.56,turn,P.sepia,a*.34,7);wash(q,P.ochre,a,{base:P.gouacheWhite,under:1,k:.12,to:P.roseDust,smooth:false});for(let i=0;i<4;i++)pencil([q[i*2],q[i*2+1],q[(i*2+2)%8]],{color:P.sepia,width:1.2,alpha:a*.6,seed:8+i});
  for(const v of[.333,.667])pencil([T(.01,v),T(.5,v+.004),T(.99,v)],{color:P.sepia,width:.8,alpha:a*.28,seed:9});const n=11;for(let i=0;i<n;i++){const k=clamp(written*n-i,0,1);if(k<=0)break;const v=.10+i*.075,r=E.mulberry32(i+20),len=i===0?.42:i===n-1?.36:.80,p=[];for(let j=0;j<=len*70;j++){const u=.10+j/70;if(r()<.13){if(p.length>2)pencil(p.splice(0),{medium:'ink',color:P.indigoDeep,width:1.5,alpha:a*.8,seed:i*9+j,taperStart:.02,taperEnd:.02});else p.length=0;continue}if(j/70>len*k)break;p.push(T(u,v+(r()-.5)*(r()>.8?.034:.017)))}if(p.length>2)pencil(p,{medium:'ink',color:P.indigoDeep,width:1.5,alpha:a*.8,seed:i*9})}return k=>T(.10+(written*n%1)*.8*k,.10+Math.min(n-1,Math.floor(written*n))*.075)}
function paperBoat(x,y,s,turn=0,a=1,o={}){const c=Math.cos(turn),q=Math.sin(turn),T=(u,v)=>[x+(u*c-v*q)*s,y+(u*q+v*c)*s];if(o.wet!==undefined){G.save();G.beginPath();G.rect(x-200*s,y-200*s,400*s,218*s);G.clip()}E.charcoalTone(G,x,y+34*s,96*s,15*s,turn,P.indigo,a*.34,17);wash([T(-10,-26),T(6,-122),T(64,-22)],P.linenMid,a,{base:P.gouacheWhite,under:1,k:.35,to:P.indigo,smooth:false});wash([T(-10,-26),T(6,-122),T(-46,-24)],P.linenMid,a,{base:P.chalk,under:1,k:.16,to:P.ochre,smooth:false});
  const hull=[T(-108,-44),T(-46,-24),T(4,-14),T(62,-22),T(112,-50),T(66,34),T(-58,36)];wash(hull,P.linenMid,a,{base:P.gouacheWhite,under:1,k:.30,to:P.indigo,smooth:false});wash([T(4,-14),T(112,-50),T(66,34),T(10,36)],P.indigo,a,{under:0,k:.16,smooth:false});for(const p of[[T(-108,-44),T(-46,-24),T(4,-14),T(62,-22),T(112,-50)],[T(-108,-44),T(-58,36)],[T(-58,36),T(4,38),T(66,34)],[T(66,34),T(112,-50)],[T(-46,-24),T(6,-122)],[T(6,-122),T(64,-22)],[T(6,-122),T(-10,-24)],[T(4,-14),T(10,36)]])pencil(p,{medium:'charcoal',color:P.ironGall,width:1.5*Math.sqrt(s),alpha:a*.72,seed:18+p.length});
  for(let i=0;i<5;i++)pencil([T(-74+i*3,-22+i*10),T(-40+i*2,-16+i*9),T(-14,-10+i*9)],{medium:'ink',color:P.indigoDeep,width:1.1,alpha:a*.42,seed:30+i});chalk([T(-100,-42),T(-46,-22),T(2,-12)],{width:2.4,alpha:a*.7,seed:36});
  if(o.wet!==undefined){G.restore();E.mistVeil(G,x+4*s,y+48*s,86*s,26*s,a*.42,12);for(let i=0;i<3;i++)chalk([[x+(-112+i*20)*s,y+(17+i*14)*s],[x-36*s,y+(20+i*14)*s],[x+42*s,y+(16+i*14)*s],[x+(118-i*24)*s,y+(18+i*14)*s]],{width:2.6-i*.6,alpha:a*(.85-i*.22),seed:37+i})}}
const ridge=(y,seed,amp=60)=>{const r=E.mulberry32(seed);return Array.from({length:9},(_,i)=>[-60+i*105,y+(r()-.5)*amp])};
function hills(y,colour,a=1,seed=1,amp=70){E.paintTerrainLayer(G,ridge(y,seed,amp),H,colour,{alpha:a*.42,seed});pencil(ridge(y,seed,amp),{color:P.graphiteSoft,width:1.2,alpha:a*.36,seed})}
function river(y,t,a=1,colour=P.slateTeal){E.paintTerrainLayer(G,[[-40,y],[200,y+3],[460,y-2],[760,y+2]],H,colour,{alpha:a*.62,seed:5});const r=E.mulberry32(71);for(let i=0;i<34;i++){const d=r(),yy=y+14+d*d*(H-y-20),l=30+d*130,x=((r()*900+t*(10+d*34))%(W+300))-150,p=[[x-l,yy+3*Math.sin(t*1.6+i)],[x-l*.3,yy-3-4*d],[x+l*.4,yy+2],[x+l,yy-1]];i%3?E.dryBrushStreak(G,p,4+d*12,i%2?P.indigo:P.seaMist,a*.22,80+i,BO):chalk(p,{width:1.4+d*2.2,alpha:a*.5,seed:80+i})}}
function moon(x,y,r,a=1){E.mistVeil(G,x,y,r*3.4,r*3.2,a*.34,41,P.candleCore);E.paintOpaqueUndercoat(G,Array.from({length:20},(_,i)=>[x+Math.cos(i*Math.PI/10)*r,y+Math.sin(i*Math.PI/10)*r]),a*.92,P.chalk,true);E.watercolorBloom(G,x+r*.25,y+r*.2,r*1.1,r*.9,P.ochre,{alpha:a*.13,seed:43,dabs:2})}
function birds(x,y,t,n=5,a=1){for(let i=0;i<n;i++){const u=Math.sin(t*6+i*1.7),q=[x+i*44-(i%2)*20,y+i*17*(i%2?1:-.6)],s=13+4*(i%3);for(const d of[-1,1])pencil([q,[q[0]+d*s*.6,q[1]-s*(.42+.2*u)],[q[0]+d*s*1.4,q[1]-s*(.1-.4*u)]],{medium:'ink',color:P.ironGall,width:1.7,alpha:a*.8,seed:50+i+d,taperStart:.02,taperEnd:.6})}}
function captions(t,y=1105){const c=VOICE.caption(t),g=G,far=VOICE.captions.reduce((m,q)=>Math.min(m,Math.max(q.start-t,t-q.end,0)),9),f=1-ss(.35,1,far),b=g.createLinearGradient(0,y-150,0,H);if(f<=0)return;b.addColorStop(0,E.rgba(P.paperLight,0));b.addColorStop(.45,E.rgba(P.paperLight,.62*f));b.addColorStop(1,E.rgba(P.paperWarm,.82*f));g.fillStyle=b;g.fillRect(0,y-150,W,H-y+150);if(!c)return;const a=ss(c.start-.02,c.start+.14,t);g.save();g.font="italic 600 46px 'Lora'";g.textBaseline='middle';g.textAlign='left';const said=VOICE.words.filter(w=>w.s>=c.start-.05&&w.s<c.end+.02),W0=c.text.split(' '),sp=g.measureText(' ').width,w=W0.map(q=>g.measureText(q).width);let x=(W-w.reduce((p,q)=>p+q,0)-sp*(w.length-1))/2;
  E.drawInkFlourish(g,W/2,y-46,120,a*.6,BO,85,P.sepia);W0.forEach((q,i)=>{const o=said[i],on=!o||t>=o.s-.05;g.fillStyle=E.rgba(on?P.charcoal:P.graphiteSoft,a*(on?1:.62));g.fillText(q,x,y-(o&&t>=o.s-.05&&t<=o.e?2:0));x+=w[i]+sp});g.restore()}
// ---------- plants and hands (ChetasLua, MIT) ----------
function parsley(ctx, x, y, scale, rot, unfurl, alpha, t, boil, seed) {
  if (unfurl <= 0.01 || alpha <= 0.01) return;
  const sway = Math.sin(t * 1.45 + seed * 0.7) * 0.055;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot + sway);
  ctx.scale(scale, scale);

  const stemPts = [[0, 0], [3, -36], [-4, -78], [2, -116]];
  E.pencilStroke(ctx, stemPts, {
    medium: 'ink', color: P.oliveMoss, width: 2.0, alpha: alpha * 0.86,
    seed: seed + 1, boil: boil, progress: clamp(unfurl * 1.6, 0, 1)
  });

  const branches = [
    { base: [1, -38], tip: [-42, -72], ang: -0.72, delay: 0.14, sz: 1.05 },
    { base: [-1, -64], tip: [46, -92],  ang: 0.65,  delay: 0.24, sz: 1.0 },
    { base: [-2, -84], tip: [-30, -124], ang: -0.34, delay: 0.34, sz: 0.92 },
    { base: [1, -100], tip: [12, -142], ang: 0.12,  delay: 0.42, sz: 1.08 }
  ];

  for (let b = 0; b < branches.length; b++) {
    const br = branches[b];
    const bp = smoothstep(br.delay, br.delay + 0.44, unfurl);
    if (bp <= 0.02) continue;
    E.pencilStroke(ctx, [br.base, [(br.base[0] + br.tip[0]) * 0.5, (br.base[1] + br.tip[1]) * 0.5 - 6], br.tip], {
      medium: 'ink', color: P.oliveMoss, width: 1.25, alpha: alpha * 0.8 * bp,
      seed: seed + 20 + b * 7, boil: boil, progress: bp
    });

    const lp = smoothstep(br.delay + 0.1, br.delay + 0.52, unfurl);
    if (lp <= 0.02) continue;
    ctx.save();
    ctx.translate(br.tip[0], br.tip[1]);
    ctx.rotate(br.ang);
    ctx.scale(br.sz * (0.35 + 0.65 * lp), br.sz * (0.35 + 0.65 * lp));

    const lobes = [-0.64, 0, 0.64];
    for (let l = 0; l < lobes.length; l++) {
      ctx.save();
      ctx.rotate(lobes[l]);
      const leafPoly = [
        [0, 2], [-7, -8], [-13, -16], [-9, -22], [-12, -29],
        [-4, -28], [0, -36], [5, -28], [12, -29], [9, -21],
        [13, -15], [7, -8]
      ];
      E.watercolorPolygon(ctx, leafPoly, l === 1 ? P.sage : P.sageLight, {
        alpha: alpha * 0.60 * lp, gradColor: P.oliveMoss, edgeRim: 0.45
      });
      E.pencilStroke(ctx, leafPoly.concat([[0, 2]]), {
        medium: 'ink', color: P.pineDark, width: 0.9, alpha: alpha * 0.74 * lp,
        seed: seed + 140 + b * 13 + l * 5, boil: boil
      });
      E.pencilStroke(ctx, [[0, 0], [0, -26]], {
        medium: 'ink', color: P.pineDark, width: 0.6, alpha: alpha * 0.5 * lp,
        seed: seed + 180 + b * 11 + l, boil: boil
      });
      ctx.restore();
    }
    ctx.restore();
  }
  ctx.restore();
}

function sage(ctx, x, y, scale, rot, unfurl, alpha, t, boil, seed) {
  if (unfurl <= 0.01 || alpha <= 0.01) return;
  const sway = Math.sin(t * 1.2 + seed) * 0.05;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot + sway);
  ctx.scale(scale, scale);

  const stem = [[0, 0], [6, -42], [2, -88], [-8, -134], [-14, -166]];
  E.pencilStroke(ctx, stem, {
    medium: 'graphite', color: P.sepia, width: 2.0, alpha: alpha * 0.84,
    seed: seed + 2, boil: boil, progress: clamp(unfurl * 1.5, 0, 1)
  });

  const leaves = [
    { px: 4, py: -36, ang: -0.95, len: 50, wid: 15, d: 0.12 },
    { px: 5, py: -42, ang:  0.88, len: 48, wid: 14, d: 0.16 },
    { px: 3, py: -78, ang: -0.78, len: 56, wid: 16, d: 0.26 },
    { px: 2, py: -84, ang:  0.76, len: 52, wid: 15, d: 0.30 },
    { px: -5, py: -118, ang: -0.62, len: 46, wid: 13, d: 0.40 },
    { px: -6, py: -122, ang:  0.60, len: 42, wid: 12, d: 0.44 },
    { px: -12, py: -156, ang: -0.14, len: 40, wid: 12, d: 0.54 }
  ];

  for (let i = 0; i < leaves.length; i++) {
    const lf = leaves[i];
    const lp = smoothstep(lf.d, lf.d + 0.42, unfurl);
    if (lp <= 0.02) continue;
    ctx.save();
    ctx.translate(lf.px, lf.py);
    ctx.rotate(lf.ang);
    ctx.scale(0.32 + 0.68 * lp, 0.32 + 0.68 * lp);

    const L = lf.len, W = lf.wid;
    const poly = [
      [0, 0], [-W * 0.72, -L * 0.25], [-W, -L * 0.56],
      [-W * 0.52, -L * 0.84], [0, -L], [W * 0.52, -L * 0.84],
      [W, -L * 0.56], [W * 0.72, -L * 0.25]
    ];
    E.watercolorPolygon(ctx, poly, i % 2 === 0 ? P.sageLight : P.sage, {
      alpha: alpha * 0.58 * lp, gradColor: P.lavenderMist, edgeRim: 0.45
    });
    E.pencilStroke(ctx, poly.concat([[0, 0]]), {
      medium: 'ink', color: P.oliveMoss, width: 0.95, alpha: alpha * 0.72 * lp,
      seed: seed + 260 + i * 11, boil: boil
    });
    E.pencilStroke(ctx, [[0, -2], [0, -L * 0.88]], {
      medium: 'ink', color: P.oliveMoss, width: 0.7, alpha: alpha * 0.55 * lp,
      seed: seed + 300 + i * 5, boil: boil
    });
    E.chalkHighlight(ctx, [[-W * 0.45, -L * 0.28], [-W * 0.65, -L * 0.58], [-W * 0.22, -L * 0.84]], {
      width: 1.1, alpha: alpha * 0.36 * lp, seed: seed + 340 + i, boil: boil
    });
    ctx.restore();
  }
  ctx.restore();
}

function rosemary(ctx, x, y, scale, rot, unfurl, alpha, t, boil, seed) {
  if (unfurl <= 0.01 || alpha <= 0.01) return;
  const sway = Math.sin(t * 1.35 + seed * 1.3) * 0.055;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot + sway);
  ctx.scale(scale, scale);

  const stemPts = [[0, 0], [-5, -45], [4, -98], [-2, -150], [5, -190]];
  const stemS = E.sampleSpline(stemPts, 6, false);
  E.pencilStroke(ctx, stemPts, {
    medium: 'ink', color: P.rawUmber, width: 2.2, alpha: alpha * 0.88,
    seed: seed + 3, boil: boil, progress: clamp(unfurl * 1.45, 0, 1)
  });

  const needleNodes = 17;
  for (let i = 1; i < needleNodes; i++) {
    const frac = i / needleNodes;
    const np = smoothstep(frac * 0.60, frac * 0.60 + 0.36, unfurl);
    if (np <= 0.02) continue;

    const idx = Math.min(stemS.length - 1, Math.floor(frac * (stemS.length - 1)));
    const pt = stemS[idx];
    const len = (25 + Math.sin(frac * Math.PI) * 18) * np;

    for (let side = -1; side <= 1; side += 2) {
      const ang = -Math.PI * 0.5 + side * (0.58 + (i % 3) * 0.14);
      const mx = pt.x + Math.cos(ang) * len * 0.55;
      const my = pt.y + Math.sin(ang) * len * 0.55 - 3;
      const ex = pt.x + Math.cos(ang - side * 0.18) * len;
      const ey = pt.y + Math.sin(ang - side * 0.18) * len;

      E.pencilStroke(ctx, [[pt.x, pt.y], [mx, my], [ex, ey]], {
        medium: 'ink', color: i % 2 === 0 ? P.pineDark : P.sage,
        width: 2.0, alpha: alpha * 0.78 * np,
        seed: seed + 400 + i * 13 + side * 5, boil: boil
      });
    }

    if (i % 4 === 2 && i > 3 && i < needleNodes - 2) {
      const bx = pt.x + (i % 8 === 2 ? -8 : 8);
      const by = pt.y - 6;
      E.watercolorBloom(ctx, bx, by, 7.5 * np, 6.0 * np, P.lavenderMist, {
        alpha: alpha * 0.62 * np, seed: seed + 510 + i, dabs: 1, multiply: false
      });
      E.watercolorBloom(ctx, bx + 1.5, by - 1.5, 4.2 * np, 3.8 * np, P.indigo, {
        alpha: alpha * 0.52 * np, seed: seed + 520 + i, dabs: 1, multiply: false
      });
    }
  }
  ctx.restore();
}

function thyme(ctx, x, y, scale, rot, unfurl, alpha, t, boil, seed) {
  if (unfurl <= 0.01 || alpha <= 0.01) return;
  const sway = Math.sin(t * 1.55 + seed * 0.9) * 0.06;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rot + sway);
  ctx.scale(scale, scale);

  const twigs = [
    [[0, 0], [-6, -38], [-19, -78], [-28, -118]],
    [[0, -14], [11, -52], [20, -96], [28, -134]],
    [[-4, -38], [2, -80], [-4, -124], [3, -160]]
  ];

  for (let tw = 0; tw < twigs.length; tw++) {
    const pts = twigs[tw];
    const sp = E.sampleSpline(pts, 7, false);
    const tp = smoothstep(tw * 0.12, tw * 0.12 + 0.55, unfurl);
    if (tp <= 0.02) continue;

    E.pencilStroke(ctx, pts, {
      medium: 'ink', color: P.sepia, width: 1.25, alpha: alpha * 0.80 * tp,
      seed: seed + 600 + tw * 17, boil: boil, progress: tp
    });

    for (let i = 2; i < sp.length - 1; i += 2) {
      const frac = i / sp.length;
      if (frac > tp) break;
      const p = sp[i];
      const lA = alpha * 0.72 * smoothstep(frac - 0.12, frac + 0.1, tp);
      for (let side = -1; side <= 1; side += 2) {
        ctx.save();
        ctx.translate(p.x + side * (5.5 + (i % 3)), p.y - 3);
        ctx.rotate(side * 0.55);
        ctx.fillStyle = E.rgba(i % 4 === 0 ? P.oliveMoss : P.sage, lA);
        ctx.beginPath();
        ctx.ellipse(0, 0, 5.0, 2.8, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = E.rgba(P.pineDark, lA * 0.78);
        ctx.lineWidth = 0.6;
        ctx.stroke();
        ctx.restore();
      }
    }

    if (tp > 0.72) {
      const tip = sp[sp.length - 1];
      const flA = alpha * smoothstep(0.72, 1.0, tp);
      E.watercolorBloom(ctx, tip.x, tip.y - 4, 11, 9, P.roseDust, {
        alpha: flA * 0.65, seed: seed + 700 + tw * 11, dabs: 1, multiply: false
      });
      E.inkSplatter(ctx, tip.x, tip.y - 4, 8, 6, P.roseRust, flA * 0.68, seed + 730 + tw);
    }
  }
  ctx.restore();
}

function driftingLeaves(ctx, t, alpha, windX, count, seed) {
  if (alpha <= 0.01) return;
  const rng = E.mulberry32(seed || 3311);
  ctx.save();
  for (let i = 0; i < count; i++) {
    const startX = rng() * W;
    const startY = 80 + rng() * (H - 180);
    const speed = 26 + rng() * 34;
    const phase = rng() * Math.PI * 2;
    const x = ((startX + t * speed * windX) % (W + 140) + (W + 140)) % (W + 140) - 70;
    const y = startY + Math.sin(t * (0.9 + rng() * 0.8) + phase) * (24 + rng() * 26) + Math.cos(t * 0.4 + phase) * 12;
    const rot = t * (0.55 + rng() * 0.75) * (i % 2 ? 1 : -1) + phase;
    const sz = 4.5 + rng() * 5.2;
    const col = i % 4 === 0 ? P.sage : i % 4 === 1 ? P.oliveMoss : i % 4 === 2 ? P.sageLight : P.roseDust;

    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(rot);
    ctx.fillStyle = E.rgba(col, alpha * (0.42 + (i % 3) * 0.14));
    ctx.beginPath();
    ctx.ellipse(0, 0, sz, sz * 0.42, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = E.rgba(P.ironGall, alpha * 0.44);
    ctx.lineWidth = 0.6;
    ctx.beginPath();
    ctx.moveTo(-sz * 0.85, 0);
    ctx.lineTo(sz * 0.85, 0);
    ctx.stroke();
    ctx.restore();
  }
  ctx.restore();
}

function handLeft(ctx, bx, by, lift, alpha, boil) {
  // Graceful slender forearm & hand emerging softly from bottom-left margin (NO boxy brown block!)
  ctx.save();
  ctx.translate(bx, by + lift);
  ctx.rotate(-0.18);

  // Soft linen sleeve cuff feathering gently off the left edge
  const sleevePts = [[-320, 62], [-152, 18], [-112, 12], [-96, 56], [-138, 72], [-300, 134]];
  E.paintOpaqueUndercoat(ctx, sleevePts, alpha * 0.86, P.paperWarm, true);
  E.watercolorPolygon(ctx, sleevePts, P.indigo, { alpha: alpha * 0.28, gradColor: P.sepia, smooth: true });
  E.pencilStroke(ctx, [[-114, 12], [-104, 34], [-96, 56]], {
    medium: 'graphite', color: P.sepia, width: 1.5, alpha: alpha * 0.7, seed: 421, boil: boil
  });
  E.pencilStroke(ctx, [[-260, 44], [-150, 18], [-112, 12]], {
    medium: 'graphite', color: P.sepia, width: 1.5, alpha: alpha * 0.65, seed: 422, boil: boil
  });

  // Slender tapered wrist & metacarpal palm silhouette (soft organic anatomy)
  const handBase = [
    [-108, 18], [-58, 10], [-14, 4], [28, -4], [62, -2], [74, 12],
    [62, 30], [34, 46], [-16, 52], [-66, 52], [-102, 54]
  ];
  E.paintOpaqueUndercoat(ctx, handBase, alpha * 0.92, P.paperLight, true);
  E.watercolorPolygon(ctx, handBase, P.skinWarm, {
    alpha: alpha * 0.56, gradColor: P.skinShadow, smooth: true
  });
  E.charcoalTone(ctx, 4, 38, 42, 14, -0.1, P.sepia, alpha * 0.28, 423);

  // Natural relaxed opposable thumb curving gently forward-inward to cradle the gathered cuff (NO backward bend!)
  const thumb = [[10, 2], [38, -12], [68, -18], [84, -14], [78, -4], [52, 2], [26, 10]];
  E.paintOpaqueUndercoat(ctx, thumb, alpha * 0.9, P.paperLight, true);
  E.watercolorPolygon(ctx, thumb, P.skinWarm, { alpha: alpha * 0.56, gradColor: P.skinShadow, smooth: true });
  E.pencilStroke(ctx, [[10, 2], [38, -12], [68, -18], [84, -14], [78, -5], [52, 2]], {
    medium: 'charcoal', color: P.ironGall, width: 1.45, alpha: alpha * 0.82, seed: 424, boil: boil
  });

  // Four slender, cleanly separated articulated fingers curving softly under the cambric cuff
  const fingers = [
    [[56, -2], [88, -10], [116, -12], [134, -7],  [128, 1],   [106, -1],  [80, 2],   [58, 7]],
    [[64, 7],  [98, 3],   [130, 3],   [146, 9],   [139, 17],  [114, 14],  [86, 14],  [64, 16]],
    [[60, 17], [92, 17],  [118, 22],  [130, 29],  [122, 35],  [98, 29],   [74, 26],  [58, 26]],
    [[52, 27], [76, 32],  [96, 39],   [104, 45],  [96, 49],   [76, 43],   [52, 37]]
  ];
  for (let i = 0; i < fingers.length; i++) {
    const f = fingers[i];
    E.paintOpaqueUndercoat(ctx, f, alpha * 0.88, P.paperLight, true);
    E.watercolorPolygon(ctx, f, P.skinWarm, { alpha: alpha * 0.52, gradColor: P.skinShadow, smooth: true });
    E.pencilStroke(ctx, f.slice(0, 4), {
      medium: 'charcoal', color: P.ironGall, width: 1.35 - i * 0.08, alpha: alpha * 0.80, seed: 430 + i * 4, boil: boil
    });
    E.pencilStroke(ctx, f.slice(3), {
      medium: 'graphite', color: P.sepia, width: 1.15, alpha: alpha * 0.68, seed: 431 + i * 4, boil: boil
    });
  }

  // Continuous graceful wrist & back-of-hand contour + subtle moonlight rim
  E.pencilStroke(ctx, [[-108, 18], [-54, 10], [2, 3], [52, -2]], {
    medium: 'charcoal', color: P.ironGall, width: 1.6, alpha: alpha * 0.82, seed: 446, boil: boil, ghost: 0.14
  });
  E.pencilStroke(ctx, [[-102, 54], [-46, 52], [22, 46], [56, 36]], {
    medium: 'charcoal', color: P.ironGall, width: 1.6, alpha: alpha * 0.80, seed: 447, boil: boil
  });
  E.chalkHighlight(ctx, [[-44, 11], [14, 1], [62, -16]], { width: 1.5, alpha: alpha * 0.54, seed: 448, boil: boil });
  ctx.restore();
}

function handRight(ctx, bx, by, releaseAmt, alpha, boil) {
  // Graceful slender right forearm & hand entering softly from right margin — cleanly separated fingers!
  ctx.save();
  ctx.translate(bx, by);
  const rot = 0.12 + releaseAmt * 0.12;
  ctx.rotate(rot);
  const open = releaseAmt;

  // Soft sleeve cuff feathering gently off right margin
  const sleevePts = [[320, 68], [156, 18], [116, 12], [102, 54], [144, 68], [310, 128]];
  E.paintOpaqueUndercoat(ctx, sleevePts, alpha * 0.86, P.paperWarm, true);
  E.watercolorPolygon(ctx, sleevePts, P.sepia, { alpha: alpha * 0.24, gradColor: P.indigo, smooth: true });
  E.pencilStroke(ctx, [[116, 12], [108, 34], [102, 54]], {
    medium: 'graphite', color: P.sepia, width: 1.4, alpha: alpha * 0.68, seed: 451, boil: boil
  });

  // Slender wrist & gracefully arched feminine palm
  const palm = [
    [112, 16], [62, 8], [16, 1], [-28, -2], [-50, 12], [-44, 34], [-12, 48], [44, 52], [106, 52]
  ];
  E.paintOpaqueUndercoat(ctx, palm, alpha * 0.92, P.paperLight, true);
  E.watercolorPolygon(ctx, palm, P.skinWarm, { alpha: alpha * 0.54, gradColor: P.skinShadow, smooth: true });
  E.charcoalTone(ctx, -4, 36, 38, 13, 0.1, P.sepia, alpha * 0.28, 452);

  // Cleanly separated slender fingers (graceful index poised toward silver thread, cascading middle/ring/pinky — ZERO overlap!)
  const fingers = [
    // Index (gracefully extended upper arch pinching/guiding thread)
    [[-28, -2], [-64, -14 - open * 10], [-98, -16 - open * 16], [-116, -6 - open * 20], [-108, 2 - open * 14], [-74, -4 - open * 6], [-34, 6]],
    // Middle (poised gently below index with clear daylight between fingertips)
    [[-32, 6],  [-70, 2 - open * 6],    [-106, 4 - open * 8],   [-124, 14 - open * 8], [-115, 22 - open * 6], [-78, 13 - open * 2], [-38, 15]],
    // Ring (softly trailing below middle)
    [[-30, 17], [-66, 18],              [-98, 24],              [-112, 34],            [-102, 40],            [-72, 29],            [-34, 25]],
    // Pinky (delicate lower curve)
    [[-24, 28], [-54, 32],              [-80, 40 + open * 3],   [-90, 49 + open * 4],  [-80, 54 + open * 4],  [-54, 43],            [-26, 36]]
  ];
  for (let i = 3; i >= 0; i--) {
    const f = fingers[i];
    E.paintOpaqueUndercoat(ctx, f, alpha * 0.88, P.paperLight, true);
    E.watercolorPolygon(ctx, f, P.skinWarm, { alpha: alpha * 0.52, gradColor: P.skinShadow, smooth: true });
    E.pencilStroke(ctx, f.slice(0, 4), {
      medium: 'charcoal', color: P.ironGall, width: 1.35 - i * 0.08, alpha: alpha * 0.80, seed: 460 + i * 4, boil: boil
    });
    E.pencilStroke(ctx, f.slice(3), {
      medium: 'graphite', color: P.sepia, width: 1.12, alpha: alpha * 0.68, seed: 461 + i * 4, boil: boil
    });
  }

  // Opposable slender thumb tucked gently across lower palm side (cleanly below index!)
  const thX = lerp(-86, -74, open);
  const thY = lerp(22, 42, open);
  const thumb = [[-12, 34], [-38, 38 + open * 6], [-64, 34 + open * 10], [thX, thY], [-74, thY - 9], [-48, 24 + open * 4], [-18, 24]];
  E.paintOpaqueUndercoat(ctx, thumb, alpha * 0.9, P.paperLight, true);
  E.watercolorPolygon(ctx, thumb, P.skinWarm, { alpha: alpha * 0.56, gradColor: P.skinShadow, smooth: true });
  E.pencilStroke(ctx, thumb.slice(0, 5), {
    medium: 'charcoal', color: P.ironGall, width: 1.4, alpha: alpha * 0.82, seed: 454, boil: boil
  });

  E.pencilStroke(ctx, [[112, 16], [56, 7], [6, 0], [-28, -2]], {
    medium: 'charcoal', color: P.ironGall, width: 1.6, alpha: alpha * 0.82, seed: 474, boil: boil, ghost: 0.14
  });
  E.pencilStroke(ctx, [[106, 52], [44, 52], [-14, 48], [-40, 38]], {
    medium: 'charcoal', color: P.ironGall, width: 1.6, alpha: alpha * 0.80, seed: 475, boil: boil
  });
  E.chalkHighlight(ctx, [[56, 7], [-24, -4], [-76, -15 - open * 10], [-110, -10 - open * 16]], {
    width: 1.5, alpha: alpha * 0.56, seed: 476, boil: boil
  });
  ctx.restore();

  const lx = lerp(-112, -104, open);
  const ly = lerp(-4, -18, open);
  return {
    x: bx + lx * Math.cos(rot) - ly * Math.sin(rot),
    y: by + lx * Math.sin(rot) + ly * Math.cos(rot)
  };
}
