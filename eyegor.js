/* Eyegor for the web. Drawing ported from eyegor.pyw (MIT). No network calls, nothing stored. */
(() => {
const LOOKS = {
  classic:["Classic","#3fa7d6","#1f6f99","#8fd3f2","#fdfdff","#ff6b6b","#b23b3b","round"],
  hazel:["Hazel","#a9743a","#6b4423","#d9b06f","#fdfdff","#4f9d69","#2f6b45","round"],
  emerald:["Emerald","#3fae72","#1f7048","#93dfb4","#fdfdff","#f2a03d","#a8661b","round"],
  violet:["Violet","#8d6bd1","#573a96","#c7b3f0","#fdfdff","#3fb5a3","#227467","round"],
  cat:["Cat eye","#e3b729","#94700d","#f7e08a","#fdfdff","#444a5c","#23262f","slit"],
  goat:["Goat eye","#d9a441","#8a6118","#f3d594","#fdfdff","#8a5a3b","#573520","bar"],
  robot:["Robot","#ff5b4d","#9c241a","#ffb0a8","#dfe6ee","#7c8aa0","#4d586a","square"],
  zombie:["Up all night","#b7c94a","#6f7c20","#dfe99a","#f4f1d2","#7a6f8f","#4a4259","small"]
};
const OUTFITS = {none:"Nothing",glasses:"Glasses",grad:"Graduation cap",tophat:"Top hat",party:"Party hat",bow:"Bow tie",scarf:"Scarf"};
const LINE="#7d7f99",VEIN="#f28ca0",LID="#f9cfd6",LEG="#8d90a8",BROW="#c3cedb",BLUSH="#ffb7c5",INK="#2d2d2d",WATER="#5bc0eb";
const {sin,cos,PI,abs,max,min,hypot}=Math, pick=a=>a[Math.random()*a.length|0];

/* Holiday costumes. P maps points relative to the eyeball, as in the app. */
const smooth=(c,p,fill,line,lw=1)=>{const n=p.length,m=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2];c.beginPath();c.moveTo(...m(p[n-1],p[0]));
  for(let i=0;i<n;i++)c.quadraticCurveTo(...p[i],...m(p[i],p[(i+1)%n]));c.closePath();c.fillStyle=fill;c.fill();if(line){c.strokeStyle=line;c.lineWidth=lw;c.stroke()}};
function costume(c,k,P,ell,path,ry,f,t){
  const top=-ry,at=(x,y)=>P(x,y)[0],text=(s,x,y,z)=>{c.font=`700 ${z}px Lexend,sans-serif`;c.textAlign="center";c.textBaseline="middle";c.fillStyle=INK;c.fillText(s,x,y);c.textBaseline="alphabetic"};
  const dot=(x,y,r,col,line)=>ell(...at(x,y),r,r,col,line,1);
  const heart=(x,y,r)=>smooth(c,P(x,y+r,x-r*1.5,y-r*.4,x-r*.9,y-r*1.5,x,y-r*.5,x+r*.9,y-r*1.5,x+r*1.5,y-r*.4),"#e8415c");
  const star=(x,y,r,col)=>{const v=[];for(let i=0;i<10;i++){const q=i%2?r*.45:r;v.push(x+q*sin(i*PI/5),y-q*cos(i*PI/5))}path(P(...v),col,0,0,1)};
  if(k==="newyear"){path(P(-14,top+4,14,top+4,0,top-24),"#f4c542","#a9821a",1,1);path(P(-10,top-3,10,top-3),0,"#2b2b35",3);star(0,top-25,7,"#fff3b0");
    ["#ff6b6b","#5bc0eb","#8d6bd1","#3fae72","#ff8fb1","#f4c542"].forEach((col,i)=>dot(-45+i*18,top-12+(t*.6+i*23)%48,2.5,col))}
  if(k==="valentine"){for(const s of [-1,1]){path(P(s*9,top+3,s*14,top-11),0,"#c0392b",2);heart(s*15,top-14,6)}heart(-f*14,ry*.52,6)}
  if(k==="patrick"){path(P(-13,top+4,13,top+4,14,top-17,-14,top-17),"#2e8b57",0,0,1);path(P(-13,top+2,13,top+2,13,top-5,-13,top-5),"#1c4d32",0,0,1);path(P(-5,top+2,5,top+2,5,top-6,-5,top-6),0,"#f4c542",2,1);path(P(-22,top+4,22,top+4),0,"#2e8b57",4);
    for(const [x,y] of [[0,-7],[-4,-1],[4,-1]])dot(16+x,top-12+y,4,"#5fd38d");path(P(16,top-12,18,top-3),0,"#5fd38d",2)}
  if(k==="nowruz"){for(let i=-6;i<7;i++)path(P(i*2.2,top,i*3+sin(t*.05+i)*1.2,top-20+abs(i)*.8),0,i%2?"#4caf50":"#2f8f3f",2.5);
    path(P(-16,top-6,16,top-6,13,top+5,-13,top+5),"#3a9fbf","#22687f",1,1);path(P(-15,top-5,15,top-5),0,"#d62f3c",4);for(const s of [-8,8])path(P(0,top-5,s,top-10,s,top),"#d62f3c","#8f1c26",1,1);
    let [x,y]=at(-f*36,ry*.9);ell(x,y,13,12,"#cfe6f0","#7d9fb0",1.5);x+=sin(t*.06)*3;path([[x+4,y+1],[x+10,y-4],[x+10,y+6]],"#f0662a",0,0,1);ell(x-.5,y+1,5.5,4,"#ff8a3c");ell(x-3,y,1,1,INK)}
  if(k==="easter"){for(const s of [-1,1]){smooth(c,P(s*5,top+5,s*2,top-16,s*9,top-30,s*17,top-16,s*15,top+6),"#fff",LINE,2);smooth(c,P(s*8,top+1,s*6,top-13,s*9,top-22,s*13,top-13,s*12,top+1),BLUSH)}
    const [x,y]=at(-f*31,ry*.95);ell(x,y,8,11,"#a98be0","#6d53a3",1);path([[x-7,y-2],[x-3,y+2],[x+1,y-2],[x+6,y+2]],0,"#ffe66d",2)}
  if(k==="earth"){path(P(0,top+2,0,top-14),0,"#3c8d4f",3);for(const s of [-1,1])smooth(c,P(0,top-11,s*6,top-23,s*21,top-21,s*14,top-9),"#58b368","#2f7a40")}
  if(k==="july4"){path(P(-12,top+4,12,top+4,14,top-22,-14,top-22),"#fff","#888",1,1);for(const x of [-9,-1.5,6])path(P(x,top-2,x+4,top-2,x+4.4,top-22,x-.4,top-22),"#c8323c",0,0,1);path(P(-13,top+4,13,top+4,13,top-5,-13,top-5),"#3f60bd",0,0,1);star(0,top-1,5,"#fff");path(P(-21,top+4,21,top+4),0,"#3f60bd",4)}
  if(k==="sight"){const s=-f*41;path(P(s,ry*.2,s,ry+14),0,"#a87046",3);path(P(s-14,-26,s+14,-26,s+14,14,s-14,14),"#fff","#555",1.5,1);text("E",...at(s,-16),15);text("F P",...at(s,-2.5),9.5);text("T O Z",...at(s,7.5),6.5)}
  if(k==="halloween"){path(P(-13,top+3,13,top+3,6,top-14,12,top-25,-3,top-19),"#66488a",0,0,1);path(P(-13,top+3,13,top+3,11,top-3,-11,top-3),"#f08a24",0,0,1);path(P(-24,top+5,24,top+5),0,"#66488a",5);
    const [x,y]=at(-f*33,ry*.95);path([[x,y-8],[x+2,y-13]],0,"#58b368",3);for(const d of [-6,6,0])ell(x+d,y+.5,7,9.5,"#f08a24","#b8600f",1);for(const d of [-5,5])path([[x+d-3,y-1],[x+d+3,y-1],[x+d,y-6]],INK,0,0,1);path([[x-6,y+4],[x-2,y+6],[x+2,y+4],[x+6,y+6]],0,INK,2)}
  if(k==="feathers")["#a8492a","#d9822b","#e8b931","#c8502d","#e8b931","#d9822b","#a8492a"].forEach((col,i)=>{const a=(-75+25*i)*PI/180,u=sin(a),w=-cos(a),v=[];for(const [l,s] of [[18,0],[32,-8],[45,-7],[50,0],[45,7],[32,8]])v.push(u*l-w*s,w*l+u*s);smooth(c,P(...v),col,"#6b3410")});
  if(k==="thanksgiving"){path(P(f*2,ry*.5,f*12,ry*.5,f*8,ry*.78),"#f4a62a","#a96a10",1,1);smooth(c,P(f*3,ry*.58,-f*2,ry*.95,f*6,ry*.8),"#c8323c")}
  if(k==="christmas"){path(P(-f*18,top+5,-f*13,top-10,-f*3,top-21,f*9,top-22,f*21,top-13,f*27,top-3,f*21,top-6,f*17,top-5,f*18,top+5),"#d62f3c","#8f1c26",1,1);path(P(-18,top+5,18,top+5),0,"#c9d3dc",9);path(P(-18,top+5,18,top+5),0,"#fff",7);dot(f*27,top-1,6,"#fff","#c9d3dc")}
}

/* Draw one Eyegor with its feet at (0,0). o: look, outfit, f(acing), sx, sy, tilt, step, bob, eyes, gaze:[x,y], t, extra */
function draw(c,o){
  const [,IRIS,DARK,LIGHT,BALL,SHOE,SHOED,pupil]=LOOKS[o.look||"classic"];
  const f=o.f||1,sx=o.sx??1,sy=o.sy??1,step=o.step||0,t=o.t||0,eyes=o.eyes||"open",fit=o.outfit||"none";
  const back=sx<0,rx=28*max(abs(sx),.08),ry=28*sy,by=-(o.bob||0)-17-ry,gy=-(o.bob||0),a=(o.tilt||0)*PI/180;
  const rot=(x,y)=>[x*cos(a)-(y-by)*sin(a),by+x*sin(a)+(y-by)*cos(a)];
  c.lineCap="round";c.lineJoin="round";
  const ell=(x,y,w,h,fill,line,lw,r=0)=>{c.beginPath();c.ellipse(x,y,abs(w),abs(h),r,0,2*PI);if(fill){c.fillStyle=fill;c.fill()}if(line){c.strokeStyle=line;c.lineWidth=lw;c.stroke()}};
  const path=(p,fill,line,lw,close)=>{c.beginPath();p.forEach(([x,y],i)=>i?c.lineTo(x,y):c.moveTo(x,y));if(close)c.closePath();if(fill){c.fillStyle=fill;c.fill()}if(line){c.strokeStyle=line;c.lineWidth=lw;c.stroke()}};
  const curve=(p,line,lw)=>{c.beginPath();c.moveTo(...p[0]);c.quadraticCurveTo(...p[1],...p[2]);c.strokeStyle=line;c.lineWidth=lw;c.stroke()};
  const PT=(...v)=>{const r=[];for(let i=0;i<v.length;i+=2)r.push(rot(v[i]*rx/28,by+v[i+1]));return r};
  if(fit==="thanksgiving")costume(c,"feathers",PT,ell,path,ry,f,t);
  for(const s of [-1,1]){
    const lift=max(0,step*s)*5,hx=s*9*min(1,abs(sx)+.4),fx0=s*10+step*s*7,fy0=gy-4-lift,hy=by+ry*.85;
    const foot=rot(fx0,fy0);
    curve([rot(hx,hy),rot((hx+fx0)/2+f*4,(hy+fy0)/2),foot],LEG,3);
    ell(foot[0]+f*3,foot[1],7.5,4.5,SHOE,SHOED,1.5);
    path([[foot[0]+f*3-6,foot[1]+3],[foot[0]+f*3+6,foot[1]+3]],0,"#fff",1.5);
  }
  if(back)path([[0,by],[4,by+10]],0,VEIN,6);
  ell(0,by,rx,ry,BALL,LINE,2.5,a);
  const hl=rot(-rx*.45,by-ry*.5);ell(hl[0],hl[1],rx*.18,ry*.12,"#fff",0,0,a);
  for(const [g,ln] of [[150,.32],[180,.38],[208,.3]]){
    const q=(f>0?g:180-g)*PI/180,P=(k,d=0)=>rot(rx*k*cos(q),by+ry*k*sin(q)+d);
    curve([P(1),P(1-ln/2,2),P(1-ln)],VEIN,1.5);
  }
  if(back)ell(0,by,5,5,VEIN);
  const outfit=()=>{
    const top=-ry,P=PT;costume(c,fit,P,ell,path,ry,f,t);
    if(fit==="grad"){path(P(-13,top+7,13,top+7,13,top-3,-13,top-3),"#3a4054","#8a92a8",1,1);path(P(-24,top-4,0,top-12,24,top-4,0,top+3),"#4b5268","#8a92a8",1,1);path(P(0,top-5,18,top-2,19,top+9),0,"#e8b931",2)}
    if(fit==="tophat"){path(P(-12,top+4,12,top+4,14,top-17,-14,top-17),"#3d4155","#8a92a8",1,1);path(P(-12,top+2,12,top+2,13,top-4,-13,top-4),"#c0392b",0,0,1);path(P(-21,top+4,21,top+4),0,"#8a92a8",4)}
    if(fit==="party"){path(P(-13,top+4,13,top+4,0,top-20),"#ff8fb1","#c75a80",1,1);path(P(-9,top-2,9,top-5),0,"#ffe66d",3);ell(...P(0,top-20)[0],4,4,"#ffe66d")}
    if(fit==="bow"){const y=ry*.86;path(P(0,y,-13,y-7,-13,y+7),"#c0392b","#7e1f15",1,1);path(P(0,y,13,y-7,13,y+7),"#c0392b","#7e1f15",1,1);ell(...P(0,y)[0],3,3,"#7e1f15")}
    if(fit==="scarf"){const y=ry*.78;curve(P(-19,y-2,0,y+12,19,y-2),"#3a7ca5",8);path(P(-12*f,y+3,-17*f,y+17),0,"#2c6186",7)}
    if(fit==="glasses"&&!back){const [x,y]=P(f*5,-1)[0];ell(x,y,17*rx/28,17,0,"#33363f",3);path(P(f*-12,-2,-f*27,-6),0,"#33363f",3)}
  };
  if(back||abs(sx)<.3){outfit();return}
  let [lx,ly]=o.gaze||[0,0];
  if(["sleep","blink","x"].includes(eyes))lx=ly=0;
  if(eyes==="happy"){lx*=.5;ly=-5}
  const [ix,iy]=rot((f*4+lx)*abs(sx),by+ly),ir=eyes==="puppy"?14:13;
  ell(ix,iy,ir*sx,ir*sy,IRIS,DARK,2);ell(ix,iy,ir*.7*sx,ir*.7*sy,0,LIGHT,1.5);
  if(eyes==="x"){path([[ix-6,iy-6],[ix+6,iy+6]],0,INK,3);path([[ix-6,iy+6],[ix+6,iy-6]],0,INK,3)}
  else{
    const pr={wide:4,puppy:8.5}[eyes]||6,[pw,ph]={slit:[.42,1.7],bar:[1.6,.6],small:[.65,.65]}[pupil]||[1,1];
    if(pupil==="bar"||pupil==="square"){c.fillStyle=INK;c.fillRect(ix-pr*pw,iy-pr*ph,2*pr*pw,2*pr*ph)}else ell(ix,iy,pr*pw*sx,pr*ph*sy,INK);
    ell(ix-3.5,iy-4.5,2.5,2.5,"#fff");ell(ix+4.5,iy+3.5,1.5,1.5,"#fff");
  }
  const lid=(deg,up)=>{const g=deg*PI/180;c.beginPath();if(up)c.ellipse(0,by,rx,ry,a,PI+g,2*PI-g);else c.ellipse(0,by,rx,ry,a,g,PI-g);c.closePath();c.fillStyle=LID;c.fill();c.strokeStyle=LINE;c.lineWidth=2;c.stroke()};
  const [tp,bt]={blink:[0,0],sleep:[0,0],happy:[90,22]}[eyes]||[90,90];
  if(tp<90)lid(tp,1);if(bt<90)lid(bt,0);
  if(eyes==="sleep")for(const k of [-1,0,1])path([[k*9,by+1],[k*11,by+6]],0,INK,1.5);
  for(const s of [-1,1])ell(...rot(s*rx*.62,by+ry*.55),5,2.5,BLUSH);
  outfit();
  const arm=(s,hx,hy)=>{const ax=s*rx*.92,ay=by+8;curve([[ax,ay],[(ax+hx)/2+s*3,(ay+hy)/2+5],[hx,hy]],LEG,3);ell(hx,hy,4,4,"#fff",LEG,1.5)};
  if(o.prop==="wave"){const w=sin(t*.35)*8;arm(1,42+w*.6,by-16-abs(w)*.4)}
  if(o.prop==="sip"){const x=f*36,y=by+12;path([[x-8,y-11],[x+8,y-11],[x+6,y+11],[x-6,y+11]],"#d8ebf4","#7d9fb0",1,1);path([[x-7,y-1],[x+7,y-1],[x+6,y+10],[x-6,y+10]],WATER,0,0,1);path([[x+f*2,y+8],[x-f*3,y-15],[x-f*11,y-18]],0,"#ff6b6b",2.5);arm(f,x-f*7,y+2)}
  if(o.prop==="skate"){path([[-25,-10],[-18,-8],[18,-8],[25,-10]],0,"#a87046",4);for(const k of [-14,14])ell(k,-4,3.5,3,"#ffd166","#555",1)}
  if((eyes==="wide"||eyes==="puppy")&&!["grad","tophat","party"].includes(fit)){
    const b=by-ry-7,p=eyes==="wide"?[[-13,b+1],[0,b-7],[13,b+1]]:f>0?[[-13,b-3],[0,b-1],[13,b+4]]:[[-13,b+4],[0,b-1],[13,b-3]];
    curve(p.map(q=>rot(...q)),BROW,3);
  }
  const head=gy-17-56*sy,note=(s,x,y,size,col)=>{c.font=`700 ${size}px Lexend,sans-serif`;c.textAlign="center";c.fillStyle=col;c.fillText(s,x,y)};
  if(o.extra==="pin"){path([[-22,head+6],[-17,head+14]],0,"#9aa3b0",2);ell(-26,head+2,5.5,5.5,"#e74c3c","#a93226",1.5)}
  if(o.extra==="zzz")for(let i=0;i<3;i++){const p=(t*.5+i*25)%75;note("z",30+p*.4,head-p*.5,12+i*3,"#9db2dc")}
  if(o.extra==="notes"||o.extra==="hearts")for(let i=0;i<2;i++){const p=(t+i*30)%60;note(o.extra==="notes"?"♪":"♥",(i?-40:40)+sin(p*.2)*5,head+10-p*.5,18,o.extra==="notes"?"#a896ff":"#ff8aa3")}
  if(o.extra==="water"){const y=head+18+sin(t*.2)*3;path([[48,y-12],[41,y],[55,y]],WATER,0,0,1);ell(48,y,7,7,WATER)}
  if(o.extra==="walk")note("!",48,head+20+sin(t*.3)*3,24,"#ff9a6b");
}

const dpr=min(2,devicePixelRatio||1), still=matchMedia("(prefers-reduced-motion: reduce)");
const paint=(cv,o,scale=1)=>{const w=cv.clientWidth,h=cv.clientHeight;if(!w)return;if(cv.width!==(w*dpr|0)){cv.width=w*dpr|0;cv.height=h*dpr|0}
  const c=cv.getContext("2d");c.setTransform(dpr,0,0,dpr,0,0);c.clearRect(0,0,w,h);c.translate(w/2,h-6);c.scale(scale,scale);draw(c,o)};

/* ---------- the walking one ---------- */
const $=s=>document.querySelector(s), pet=$("#pet"), cv=$("#pet canvas"), bub=$("#bubble"), holdBtn=$("#hold");
const S={look:"classic",outfit:"none",x:innerWidth*.62,y:0,vx:0,vy:0,f:-1,t:0,act:"walk",at:0,dur:220,pinned:still.matches,rem:null,remAt:0,blink:90,air:false,drag:null};
let mouse=[innerWidth*.4,innerHeight*.4], bubT=0;
const say=(s,ms=3200)=>{bub.textContent=s;bub.hidden=!s;clearTimeout(bubT);if(s&&ms)bubT=setTimeout(()=>bub.hidden=true,ms)};
const go=(act,dur)=>{S.act=act;S.at=0;S.dur=dur};
const hold=on=>{S.pinned=on;holdBtn.setAttribute("aria-pressed",on);holdBtn.textContent=on?"Set free":"Stay put"};
function remind(kind){S.rem=kind;S.remAt=0;go("alert",150);say(kind==="water"?"Sip sip! Time for some water.":"50 minutes straight! Walk time.",0)}
function boop(){
  if(S.rem){say(S.rem==="water"?"Glug glug! Well done.":"Welcome back!");S.rem=null;go("celebrate",110);return}
  if(S.pinned&&!still.matches){hold(false);say("Free again!");go("celebrate",70);return}
  go("boop",45);say(pick(["Boop!","Hehe!","That tickles!","Hi hi!","Again! Again!"]),1600);
}
function next(){
  if(S.rem){go("beg",1e9);return}
  if(S.pinned){go("idle",200);return}
  const r=Math.random();
  if(r<.6){S.f=S.x<80?1:S.x>innerWidth-80?-1:Math.random()<.5?1:-1;go("walk",160+Math.random()*260)}
  else if(r<.82)go("idle",70+Math.random()*90); else if(r<.92)go("spin",50); else go("dance",130);
}
function frame(n){
  S.t+=n;S.at+=n;const W=innerWidth,A=S.act,T=S.t;
  if(S.drag){}
  else if(S.air){S.x+=S.vx*n;S.y+=S.vy*n;S.vy+=1.1*n;if(S.x<34||S.x>W-34){S.vx*=-.6;S.x=max(34,min(W-34,S.x))}
    if(S.y>=0){S.y=0;if(S.vy>7){S.vy*=-.4;S.vx*=.6}else{S.air=false;go("boop",30)}}}
  else{
    if(A==="walk"&&!S.pinned){S.x+=S.f*1.5*n;if(S.x<40){S.x=40;S.f=1}if(S.x>W-40){S.x=W-40;S.f=-1}}
    if(A==="beg"&&!S.pinned){const d=mouse[0]-S.x;if(abs(d)>46){S.f=d>0?1:-1;S.x+=S.f*3*n}}
    if(S.rem){const was=S.remAt;S.remAt+=n;if(was<170&&S.remAt>=170)say("Pleeease? (Click me.)",0);if(S.remAt>900){S.rem=null;say("Fine. I'll ask again later.");go("idle",90)}}
    if(S.at>S.dur)next();
  }
  S.x=max(34,min(W-34,S.x));
  const o={look:S.look,outfit:S.outfit,f:S.f,t:T,sx:1,sy:1+.025*sin(T*.12),eyes:"open",extra:S.rem||(S.pinned?"pin":null)};
  const moving=A==="walk"&&!S.pinned||A==="beg"&&!S.pinned&&abs(mouse[0]-S.x)>46;
  if(moving&&!S.air){o.step=sin(T*(A==="walk"?.45:.8));o.bob=abs(o.step)*2.5}
  if(A==="spin"){o.sx=cos(S.at/S.dur*4*PI);o.eyes="happy"}
  if(A==="dance"){o.bob=abs(sin(T*.3))*8;o.tilt=sin(T*.15)*8;o.eyes="happy";o.extra="notes"}
  if(A==="celebrate"){o.bob=abs(sin(T*.35))*10;o.eyes="happy";o.extra="hearts"}
  if(A==="boop")o.eyes="happy";
  if(A==="sleep"){o.eyes="sleep";o.sy*=.92;o.extra="zzz"}
  if(A==="alert"){o.eyes="wide";o.bob=abs(sin(T*.3))*12}
  if(A==="beg")o.eyes="puppy";
  if(S.drag||S.air){o.eyes="wide";o.step=sin(T*1.2)}
  if(T>S.blink){if(T<S.blink+4&&(o.eyes==="open"||o.eyes==="puppy"))o.eyes="blink";else if(T>=S.blink+4)S.blink=T+60+Math.random()*100}
  const base=innerHeight-$("#taskbar").offsetHeight,dx=mouse[0]-S.x,dy=mouse[1]-(base+S.y-45),d=hypot(dx,dy)||1;
  o.gaze=[dx/d*6,dy/d*5];
  pet.style.transform=`translate(${S.x-80}px,${S.y}px)`;
  const bw=bub.offsetWidth/2;bub.style.left=max(8-S.x+80+bw,min(W-8-bw-S.x+80,80))+"px";
  paint(cv,o,1.15);
}
let last=0,raf=0;
const loop=ms=>{frame(min(3,(ms-last)/33.3));last=ms;raf=requestAnimationFrame(loop)};
const start=()=>{cancelAnimationFrame(raf);if(document.hidden)return;last=performance.now();raf=requestAnimationFrame(loop)};
/* With reduced motion it stands still: it redraws only when you do something. */
const quiet=()=>{if(!still.matches)return;const m={alert:"wide",beg:"puppy",celebrate:"happy",boop:"happy",sleep:"sleep",dance:"happy"}[S.act];S.at=0;const t=S.t;S.t=0;frame(0);S.t=t};
const kick=()=>still.matches?quiet():0;
addEventListener("pointermove",e=>{mouse=[e.clientX,e.clientY];
  if(S.drag){const g=S.drag;if(!g.moved&&hypot(e.clientX-g.x0,e.clientY-g.y0)>6)g.moved=true;
    if(g.moved){S.vx=.6*S.vx+.4*(e.clientX-S.x);S.vy=.6*S.vy+.4*(e.movementY||0);S.x=e.clientX;S.y=min(0,e.clientY-(innerHeight-$("#taskbar").offsetHeight)+45)}}
  kick()},{passive:true});
const hit=$("#pet button");let clickT=0;
hit.addEventListener("pointerdown",e=>{if(e.button)return;hit.setPointerCapture(e.pointerId);S.drag={x0:e.clientX,y0:e.clientY,moved:false};S.vx=S.vy=0});
const drop=()=>{const g=S.drag;S.drag=null;if(g&&g.moved){S.dragged=true;S.vx=max(-22,min(22,S.vx));S.vy=max(-24,min(10,S.vy));if(still.matches)S.y=0;else S.air=true;say(pick(["Wheee!","I can fly!","Aaaah!"]),1400)}};
hit.addEventListener("pointerup",drop);hit.addEventListener("pointercancel",drop);
hit.addEventListener("click",e=>{if(S.dragged){S.dragged=false;return}
  if(!e.detail){boop();kick();return}
  clearTimeout(clickT);if(e.detail===2){hold(true);say("Staying put.");go("idle",200);kick()}else clickT=setTimeout(()=>{boop();kick()},230)});
holdBtn.addEventListener("click",()=>{hold(!S.pinned);say(S.pinned?"Staying put.":"Free again!");if(!S.rem)go("idle",30);kick()});
document.querySelectorAll("[data-do]").forEach(b=>b.addEventListener("click",()=>{const d=b.dataset.do;
  if(d==="water"||d==="walk")remind(d);else{S.rem=null;if(d==="nap"){go("sleep",260);say("",0)}else{go("dance",170);say("")}}kick()}));
document.addEventListener("visibilitychange",()=>still.matches||start());
addEventListener("resize",()=>{S.x=min(S.x,innerWidth-40);still.matches?quiet():0});
still.addEventListener("change",()=>{hold(still.matches);still.matches?(cancelAnimationFrame(raf),quiet()):start()});
hold(S.pinned);document.body.classList.add("live");
still.matches?quiet():start();

/* ---------- wardrobe ---------- */
const cells=[];
function rack(el,items,name){
  for(const k in items){
    const label=name==="look"?items[k][0]:items[k],l=document.createElement("label"),r=document.createElement("input"),c=document.createElement("canvas"),s=document.createElement("span");
    r.type="radio";r.name=name;r.value=k;r.checked=S[name]===k;c.setAttribute("aria-hidden","true");s.textContent=label;l.append(r,c,s);el.append(l);cells.push([c,name,k]);
    r.addEventListener("change",()=>{S[name]=k;dress();if(!S.rem){go("boop",40);say(pick(["How do I look?","Ooh, fancy."]),1800)}kick()});
  }
}
const dress=()=>cells.forEach(([c,n,k])=>paint(c,{look:S.look,outfit:S.outfit,[n]:k,gaze:[0,0]},.95));
rack($("#looks"),LOOKS,"look");rack($("#outfits"),OUTFITS,"outfit");


/* ---------- holiday strip: drawn here, so it is sharp at any size ---------- */
const hol=$("#holidays"),PARTY=[["classic","newyear","New Year",{eyes:"happy",bob:14,extra:"hearts"}],["violet","valentine","Valentine's Day",{eyes:"happy",prop:"wave"}],
  ["emerald","patrick","St. Patrick's Day",{eyes:"happy",bob:7,tilt:-4,extra:"notes"}],["violet","nowruz","Nowruz",{}],["hazel","easter","Easter",{eyes:"happy"}],
  ["emerald","earth","Earth Day",{eyes:"happy",prop:"sip"}],["classic","july4","Independence Day",{bob:9,tilt:7,prop:"skate"}],["violet","sight","World Sight Day",{}],
  ["cat","halloween","Halloween",{}],["hazel","thanksgiving","Thanksgiving",{}],["classic","christmas","Christmas",{eyes:"happy",prop:"wave"}]];
function parade(){
  const w=hol.clientWidth,q=w/1408*max(2,devicePixelRatio||1),c=hol.getContext("2d");
  hol.width=Math.round(1408*q);hol.height=Math.round(190*q);c.setTransform(q,0,0,q,0,0);
  c.fillStyle="#1a2636";c.fillRect(0,0,1408,190);
  for(const [x,y,a,b,col] of [[180,235,440,155,"#24423b"],[1030,262,610,167,"#1e3833"]]){c.beginPath();c.ellipse(x,y,a,b,0,0,2*PI);c.fillStyle=col;c.fill()}
  c.fillStyle="#0c121b";c.fillRect(0,154,1408,36);
  PARTY.forEach(([look,outfit,name,o],i)=>{c.save();c.translate((i+.5)*128,153);c.scale(1.12,1.12);draw(c,{look,outfit,t:80,gaze:[2,3],...o});c.restore();
    c.font="600 13.5px Lexend,sans-serif";c.textAlign="center";c.fillStyle="#d5dde6";c.fillText(name,(i+.5)*128,177)});
}

/* ---------- the timeline poses ---------- */
const poses={water:{eyes:"wide",extra:"water",t:8},walk:{eyes:"wide",extra:"walk",step:.7,f:-1},beg:{eyes:"puppy",gaze:[3,-4]},sulk:{eyes:"sleep",extra:"zzz",t:20}};
const pose=()=>document.querySelectorAll("[data-pose]").forEach(c=>paint(c,{gaze:[0,0],...poses[c.dataset.pose]},1.1));
const all=()=>{dress();pose();parade()};all();document.fonts?.ready.then(all);
addEventListener("resize",all);

/* ---------- install tabs ---------- */
const tabs=[...document.querySelectorAll("[role=tab]")],panes=tabs.map(t=>document.getElementById(t.getAttribute("aria-controls")));
const show=(i,focus)=>{tabs.forEach((t,j)=>{t.setAttribute("aria-selected",i===j);t.tabIndex=i===j?0:-1;panes[j].hidden=i!==j});if(focus)tabs[i].focus()};
tabs.forEach((t,i)=>{t.addEventListener("click",()=>show(i));t.addEventListener("keydown",e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){e.preventDefault();show((i+d+tabs.length)%tabs.length,1)}})});
const ua=navigator.userAgent,os=/Android|iPhone|iPad/.test(ua)?-1:/Mac/.test(ua)?1:/Linux|X11/.test(ua)?2:0;show(max(0,os));
const main=$("#get");
if(os>0){main.href=tabs[os].dataset.zip;main.textContent="Download for "+tabs[os].textContent}
if(os<0){main.href="#install";main.textContent="See how to install it on a computer"}
document.querySelectorAll("[data-copy]").forEach(b=>b.addEventListener("click",async()=>{
  const code=b.parentElement.querySelector("code");
  try{await navigator.clipboard.writeText(code.textContent.trim());b.textContent="Copied"}
  catch{getSelection().selectAllChildren(code);b.textContent="Selected, press Ctrl+C"}
  setTimeout(()=>b.textContent="Copy",2200)}));
})();
