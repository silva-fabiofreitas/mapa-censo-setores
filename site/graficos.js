// Gráficos de distribuição em HTML e CSS. Não conhecem os dados do Censo: recebem valores e devolvem a figura.
const Graficos=(()=>{
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const quantil=(v,q)=>v[Math.min(v.length-1,Math.floor(v.length*q))];
// Passo redondo (1, 2 ou 5 vezes uma potência de 10) para caber em cerca de n partes.
const passo=(largura,n)=>{const b=largura/n||1,p=10**Math.floor(Math.log10(b)),r=b/p;return(r<=1?1:r<=2?2:r<=5?5:10)*p};
const redondo=x=>+x.toPrecision(12);

// Quebras naturais (Fisher-Jenks): os cortes que minimizam a soma dos quadrados dentro das classes.
// v: valores em ordem crescente. Devolve o primeiro valor de cada classe, menos o da primeira. Valores iguais ficam sempre juntos.
function jenks(v,classes){
 const n=v.length;if(!n)return[];
 const media=v.reduce((s,x)=>s+x,0)/n,U=[],N=[0],S=[0],Q=[0]; // valores distintos e somas acumuladas, centradas na média
 for(const x of v){const y=x-media;if(x!==U.at(-1)){U.push(x);N.push(N.at(-1));S.push(S.at(-1));Q.push(Q.at(-1))}const j=U.length;N[j]++;S[j]+=y;Q[j]+=y*y}
 const m=U.length,K=Math.min(classes,m),custo=(i,j)=>Q[j]-Q[i]-(S[j]-S[i])**2/(N[j]-N[i]);
 let D=Float64Array.from({length:m+1},(_,j)=>j?custo(0,j):0);const de=[];
 for(let k=2;k<=K;k++){
  // O melhor corte nunca recua quando j cresce: dividir ao meio evita testar todos os pares.
  const E=new Float64Array(m+1).fill(Infinity),B=new Int32Array(m+1);
  const parte=(a,b,x,y)=>{if(a>b)return;const j=(a+b)>>1;let c=x;
   for(let i=x;i<=Math.min(y,j-1);i++){const t=D[i]+custo(i,j);if(t<E[j]){E[j]=t;c=i}}
   B[j]=c;parte(a,j-1,x,c);parte(j+1,b,c,y)};
  parte(k,m,k-1,m-1);D=E;de.push(B);
 }
 const cortes=[];for(let j=m,k=de.length-1;k>=0;k--){j=de[k][j];cortes.unshift(U[j])}
 return cortes;
}

// ---------- transições ----------
const calmo=()=>matchMedia('(prefers-reduced-motion:reduce)').matches; // a pessoa pediu menos movimento
const CURVA='cubic-bezier(.22,.8,.3,1)',TEMPO=450;
const surgir=(el,de=.2)=>{if(!calmo())el.animate([{opacity:de},{opacity:1}],{duration:300,easing:'ease-out'})};
// Guarda onde estava cada item com data-k e o tamanho das suas partes, para depois mover do antigo ao novo.
const PROPS=['left','width','height','backgroundColor'];
const partes=el=>{const m=new Map(),n={};for(const p of[el,...el.querySelectorAll('[style]')]){const t=p.tagName+p.className;n[t]=(n[t]||0)+1;m.set(t+n[t],p)}return m};
function foto(el){const m=new Map(),y=el.getBoundingClientRect().top;
 for(const i of el.querySelectorAll('[data-k]'))m.set(i.dataset.k,{y:i.getBoundingClientRect().top-y,p:new Map([...partes(i)].map(([t,p])=>[t,PROPS.map(c=>p.style[c])]))});return m}
// Executa desenhar(), que troca o conteúdo de el, e anima a passagem.
function suave(el,desenhar){
 const parado=calmo()||!el.offsetParent,antes=parado?null:foto(el),aberta=el.querySelector('details')?.open;desenhar();
 const d=el.querySelector('details');if(d&&aberta)d.open=true;if(parado)return;
 const agora=foto(el),op={duration:TEMPO,easing:CURVA};
 for(const i of el.querySelectorAll('[data-k]')){const a=antes.get(i.dataset.k),b=agora.get(i.dataset.k);
  if(!a){surgir(i,0);continue}
  if(Math.abs(a.y-b.y)>1)i.animate([{transform:`translateY(${a.y-b.y}px)`},{transform:'none'}],op);
  for(const[t,p]of partes(i)){const va=a.p.get(t),vb=b.p.get(t);if(!va)continue;const de={},ate={};PROPS.forEach((c,j)=>{if(va[j]&&vb[j]&&va[j]!==vb[j]){de[c]=va[j];ate[c]=vb[j]}});if(Object.keys(de).length)p.animate([de,ate],op)}}
}
// Deixa a imagem atual de um canvas por cima e a apaga aos poucos, enquanto o novo desenho aparece embaixo.
function esmaecer(cv){
 if(calmo()||!cv.clientWidth||!cv.width||cv.dataset.foto)return;cv.nextElementSibling?.classList.contains('foto')&&cv.nextElementSibling.remove();
 const f=document.createElement('canvas');f.className='foto';f.width=cv.width;f.height=cv.height;f.getContext('2d').drawImage(cv,0,0);
 f.style.cssText=`position:absolute;left:${cv.offsetLeft}px;top:${cv.offsetTop}px;width:${cv.clientWidth}px;height:${cv.clientHeight}px;pointer-events:none`;cv.after(f);
 cv.dataset.foto=1;requestAnimationFrame(()=>delete cv.dataset.foto); // uma foto por quadro basta
 f.animate([{opacity:1},{opacity:0}],{duration:TEMPO,easing:'ease-in-out',fill:'forwards'}).finished.then(()=>f.remove(),()=>f.remove());
}

// v: valores em ordem crescente. Acima do percentil 99, valores muito distantes vão para uma última faixa "ou mais".
function faixas(v){
 const max=v.at(-1),p99=quantil(v,.99),corta=max>p99*1.5&&p99>v[0],s=passo((corta?p99:max)-v[0],20);
 const lo=redondo(Math.floor(v[0]/s+1e-6)*s),n=Math.max(1,Math.ceil(((corta?p99:max)-lo)/s-1e-6)),hi=redondo(lo+n*s);
 const mais=max>hi+s*1e-6,F=Array.from({length:n+(mais?1:0)},(_,i)=>({de:redondo(lo+i*s),ate:i<n?redondo(lo+(i+1)*s):Infinity,v:[]}));
 for(const x of v)F[x>=hi?(mais&&x>hi?n:n-1):Math.min(n-1,Math.max(0,Math.floor((x-lo)/s+1e-6)))].v.push(x);
 return{F,lo,hi,s,n,mais};
}
const tabela=(cab,linhas)=>`<details><summary>Ver tabela</summary><div class="rolar"><table><thead><tr>${cab.map(c=>`<th scope="col">${esc(c)}</th>`).join('')}</tr></thead><tbody>${linhas.map(l=>`<tr>${l.map((c,i)=>i?`<td>${esc(c)}</td>`:`<th scope="row">${esc(c)}</th>`).join('')}</tr>`).join('')}</tbody></table></div></details>`;

// o: v, classe(x), cor(k), classes, fmt(x), refs [{t,v,cor}], rotulo
function histograma(el,o){
 const{F,lo,hi,n,mais}=faixas(o.v),alto=Math.max(...F.map(f=>f.v.length)),sy=Math.max(1,passo(alto,4)),topo=Math.ceil(alto/sy)*sy,N=F.length;
 const num=x=>x.toLocaleString('pt-BR'),nome=f=>f.ate===Infinity?'mais de '+o.fmt(f.de):o.fmt(f.de)+' a '+o.fmt(f.ate),pct=f=>(100*f.v.length/o.v.length).toLocaleString('pt-BR',{maximumFractionDigits:1})+'%';
 const pos=x=>Math.min(100,(x>hi?n+.5:(x-lo)/(hi-lo)*n)/N*100);
 const barras=F.map((f,j)=>{const c=Array(o.classes).fill(0);for(const x of f.v)c[o.classe(x)]++;
  return`<div class="h-col" data-k="${j}" data-dica="${esc(nome(f)+'\n'+num(f.v.length)+' setores ('+pct(f)+')')}"><div class="h-barra" style="height:${f.v.length/topo*100}%">${c.map((q,k)=>q?`<i style="flex:${q};background:${o.cor(k)}"></i>`:'').reverse().join('')}</div></div>`}).join('');
 const grade=Array.from({length:Math.round(topo/sy)+1},(_,i)=>`<span style="bottom:${i*sy/topo*100}%"><b>${num(i*sy)}</b></span>`).join('');
 const salto=Math.max(1,Math.ceil(n/4)),marcas=[];for(let i=0;i<n;i+=salto)if(n-i>=salto*.6)marcas.push([i,o.fmt(redondo(lo+i*(hi-lo)/n))]);marcas.push([n,o.fmt(hi)+(mais?' ou mais':'')]);
 const refs=o.refs.filter(r=>isFinite(r.v));
 el.innerHTML=`<div class="leg">${refs.map(r=>`<span><i style="background:${r.cor}"></i>${esc(r.t)}: <strong>${esc(o.fmt(r.v))}</strong></span>`).join('')}</div>`
  +`<div role="img" aria-label="${esc(o.rotulo)}"><p class="h-eixo">Número de setores</p><div class="h-area"><div class="h-grade">${grade}</div><div class="h-cols">${barras}${refs.map((r,j)=>`<em data-k="ref${j}" style="left:${pos(r.v)}%;background:${r.cor}"></em>`).join('')}</div></div>`
  +`<div class="h-x">${marcas.map(([i,t],k)=>`<span class="${k===0?'ini':k===marcas.length-1?'fim':k>1?'extra':''}" style="left:${k===marcas.length-1?100:i/N*100}%">${esc(t)}</span>`).join('')}</div></div>`
  +tabela(['Faixa','Setores','% dos setores'],F.map(f=>[nome(f),num(f.v.length),pct(f)]));
}

const POUCOS=10; // abaixo disso não há caixa, só os pontos
const resumo=(k,nome,v)=>{v.sort((a,b)=>a-b);return{k,nome,v,n:v.length,q:[.05,.25,.5,.75,.95].map(p=>quantil(v,p))}};
// L: saídas de resumo(). Grupos pequenos vão para o fim, para um setor isolado não liderar a lista.
function ordenar(L,modo){
 const f={maior:(a,b)=>b.q[2]-a.q[2],menor:(a,b)=>a.q[2]-b.q[2],desigual:(a,b)=>(b.q[3]-b.q[1])-(a.q[3]-a.q[1])}[modo];
 return[...L.filter(g=>g.n>=POUCOS).sort(f),...L.filter(g=>g.n<POUCOS).sort(f)];
}
// o: L (já em ordem), mostrar, ref {v}, fmt(x), clicavel, grupo, rotulo
function caixas(el,o){
 const V=o.L.slice(0,o.mostrar),pontas=V.flatMap(g=>g.n<POUCOS?[g.v[0],g.v.at(-1)]:[g.q[0],g.q[4]]);if(isFinite(o.ref))pontas.push(o.ref);
 const a=Math.min(...pontas),b=Math.max(...pontas),s=passo(b-a||1,4),lo=redondo(Math.floor(a/s+1e-6)*s),hi=redondo(Math.max(lo+s,Math.ceil(b/s-1e-6)*s)),x=v=>(v-lo)/(hi-lo)*100;
 const T=[];for(let i=0;lo+i*s<=hi+s*1e-6;i++)T.push(redondo(lo+i*s));
 const risco=isFinite(o.ref)?`<em style="left:${x(o.ref)}%"></em>`:'',grade=T.map(t=>`<s style="left:${x(t)}%"></s>`).join(''),tag=o.clicavel?'button':'div';
 const linha=g=>{const[p5,q1,m,q3,p95]=g.q,peq=g.n<POUCOS,txt=peq?`${g.nome}: só ${g.n} ${g.n===1?'setor':'setores'}\nSetor do meio: ${o.fmt(m)}`:`${g.nome}: ${g.n.toLocaleString('pt-BR')} setores\nSetor do meio: ${o.fmt(m)}\nMetade central: ${o.fmt(q1)} a ${o.fmt(q3)}\n90% dos setores: ${o.fmt(p5)} a ${o.fmt(p95)}`;
  const fig=peq?g.v.map(v=>`<u style="left:${x(v)}%"></u>`).join(''):`<i class="fio" style="left:${x(p5)}%;width:${x(p95)-x(p5)}%"></i><i class="cx" style="left:${x(q1)}%;width:${x(q3)-x(q1)}%"></i><i class="med" style="left:${x(m)}%"></i>`;
  return`<${tag} class="c-lin" data-k="${esc(g.k)}"${o.clicavel?` type="button" data-m="${esc(g.k)}"`:''} data-dica="${esc(txt)}"><span>${esc(g.nome)}${peq?` <small>${g.n} ${g.n===1?'setor':'setores'}</small>`:''}</span><span class="c-fig" aria-hidden="true">${grade}${risco}${fig}</span><b>${esc(o.fmt(m))}</b></${tag}>`};
 el.innerHTML=`<div class="c-lin c-eixo" aria-hidden="true"><span></span><span class="c-fig">${T.map((t,i)=>i&&i<T.length-1&&i!==T.length-1>>1?'':`<b class="${i===0?'ini':i===T.length-1?'fim':'extra'}" style="left:${x(t)}%">${esc(o.fmt(t))}</b>`).join('')}</span><b>Mediana</b></div><div role="group" aria-label="${esc(o.rotulo)}">${V.map(linha).join('')}</div>`
  +tabela([o.grupo,'Setores','5%','25%','Mediana','75%','95%'],V.map(g=>[g.nome,g.n,...g.q.map(o.fmt)]));
}

// ---------- correlação ----------
// Spearman para cada par de colunas, só com as linhas que têm os dois valores. Empates dividem a posição.
// Cada coluna é ordenada uma vez; para cada par, basta percorrer essa ordem.
function spearman(colunas,minimo=30){
 const N=colunas[0]?.length||0,ordem=colunas.map(c=>{const o=[];for(let i=0;i<N;i++)if(isFinite(c[i]))o.push(i);return o.sort((a,b)=>c[a]-c[b])});
 const postos=(a,b,saida)=>{const c=colunas[a],d=colunas[b],o=ordem[a].filter(i=>isFinite(d[i]));
  for(let j=0;j<o.length;){let k=j;while(k+1<o.length&&c[o[k+1]]===c[o[j]])k++;for(let m=j;m<=k;m++)saida[o[m]]=(j+k)/2;j=k+1}return o};
 const ra=new Float64Array(N),rb=new Float64Array(N);
 return colunas.map((_,a)=>colunas.slice(0,a).map((_,b)=>{
  const o=postos(a,b,ra),n=o.length;if(n<minimo)return{r:NaN,n};postos(b,a,rb);
  const m=(n-1)/2;let xy=0,xx=0,yy=0;for(const i of o){const x=ra[i]-m,y=rb[i]-m;xy+=x*y;xx+=x*x;yy+=y*y}
  return{r:xx&&yy?xy/Math.sqrt(xx*yy):NaN,n}}));
}

// ---------- dispersão ----------
// Leva um valor a uma posição de 0 a 1. Valores extremos ficam na borda, e fora conta quantos são.
function escala(v,log){
 const o=Float64Array.from(v).sort(),q=p=>quantil(o,p);let lo,hi,T=[];
 if(log){lo=q(.001)||1e-3;hi=q(.999);if(!(hi>lo))hi=lo*10;
  for(let e=Math.floor(Math.log10(lo));e<=Math.log10(hi);e++)for(const m of[1,2,5]){const t=redondo(m*10**e);if(t>=lo&&t<=hi)T.push(t)}
  if(T.length>6)T=T.filter(t=>/^1|^0\.0*1/.test(String(t)))}
 else{const corta=o.at(-1)>q(.99)*1.5&&q(.99)>o[0],s=passo((corta?q(.99):o.at(-1))-o[0]||1,5);lo=redondo(Math.floor(o[0]/s+1e-6)*s);hi=redondo(Math.max(lo+s,Math.ceil((corta?q(.99):o.at(-1))/s-1e-6)*s));
  for(let i=0;lo+i*s<=hi+s*1e-6;i++)T.push(redondo(lo+i*s))}
 const f=log?x=>Math.log(Math.max(x,1e-9)/lo)/Math.log(hi/lo):x=>(x-lo)/(hi-lo);
 return{f:x=>Math.min(1,Math.max(0,f(x))),inv:p=>log?lo*(hi/lo)**p:lo+p*(hi-lo),T,fora:o.filter(x=>x<lo||x>hi).length};
}
const DENSO=3000,NX=44,NY=32; // acima de DENSO pontos, mostra quantos há em cada célula
// o: x, y (mesmo tamanho, sem falhas), logx, logy, mx, my (medianas), fmtx, fmty, tx, ty, quad (0 a 3 por ponto)
function dispersao(cv,o){
 const cx=cv.getContext('2d'),X=escala(o.x,o.logx),Y=escala(o.y,o.logy),n=o.x.length,denso=n>DENSO,E=64,D=14,C=30,B=42;
 let L=0,A=0,W=0,H=0,cor=null,sel=0,marcado=-1,cel=null,max=0;
 if(denso){cel=new Uint32Array(NX*NY);for(let i=0;i<n;i++)cel[Math.min(NY-1,Math.floor(Y.f(o.y[i])*NY))*NX+Math.min(NX-1,Math.floor(X.f(o.x[i])*NX))]++;max=Math.max(...cel)}
 const cortes=[];if(denso)for(let k=1;k<5;k++){const c=Math.max(k+1,Math.round(max**(k/5)));if(c<=max&&c>(cortes.at(-1)||1))cortes.push(c)}
 const classe=c=>{let k=0;while(k<cortes.length&&c>=cortes[k])k++;return cortes.length?Math.round(k*4/cortes.length):2};
 const px=v=>E+X.f(v)*W,py=v=>C+(1-Y.f(v))*H;
 function desenhar(novo){
  if(novo){cor=novo.cor??cor;sel=novo.sel??sel;marcado=novo.marcado??marcado}
  const r=devicePixelRatio||1;L=cv.clientWidth;A=cv.clientHeight;if(!L||!cor)return;if(cv.width!==Math.round(L*r)||cv.height!==Math.round(A*r)){cv.width=Math.round(L*r);cv.height=Math.round(A*r)}
  W=L-E-D;H=A-C-B;cx.setTransform(r,0,0,r,0,0);cx.clearRect(0,0,L,A);cx.font='12px Inter,system-ui,sans-serif';cx.lineWidth=1;
  cx.strokeStyle=cor.grade;cx.fillStyle=cor.texto;
  cx.textAlign='right';cx.textBaseline='middle';for(const t of Y.T){const y=py(t);cx.beginPath();cx.moveTo(E,y);cx.lineTo(E+W,y);cx.stroke();cx.fillText(o.fmty(t),E-8,y)}
  cx.textBaseline='top';let fim=-1e9;for(const t of X.T){const x=px(t),s=o.fmtx(t),w=cx.measureText(s).width,c=Math.min(E+W+D-w/2,x);cx.beginPath();cx.moveTo(x,C);cx.lineTo(x,C+H);cx.stroke();if(c-w/2>fim+8){cx.textAlign='center';cx.fillText(s,c,C+H+6);fim=c+w/2}}
  cx.fillStyle=cor.forte;cx.textAlign='left';cx.fillText(o.ty+(o.logy?' (escala logarítmica)':''),4,4);cx.textAlign='right';cx.fillText(o.tx+(o.logx?' (escala logarítmica)':''),E+W+D-2,C+H+24);
  if(denso){const w=W/NX,h=H/NY;for(let j=0;j<NY;j++)for(let i=0;i<NX;i++){const c=cel[j*NX+i];if(c){cx.fillStyle=cor.rampa[classe(c)];cx.fillRect(E+i*w,C+H-(j+1)*h,w-.5,h-.5)}}}
  else{const R=n>800?3:4;for(const dentro of[false,true]){cx.fillStyle=dentro?cor.foco:cor.resto;cx.globalAlpha=dentro?.6:.4;for(let i=0;i<n;i++)if((o.quad[i]===sel)===dentro){cx.beginPath();cx.arc(px(o.x[i]),py(o.y[i]),R,0,7);cx.fill()}}cx.globalAlpha=1}
  const mx=px(o.mx),my=py(o.my);
  if(denso){cx.fillStyle=cor.fundo;cx.globalAlpha=.65;const x0=sel%2?mx:E,x1=sel%2?E+W:mx,y0=sel<2?C:my,y1=sel<2?my:C+H;cx.fillRect(E,C,W,y0-C);cx.fillRect(E,y1,W,C+H-y1);cx.fillRect(E,y0,x0-E,y1-y0);cx.fillRect(x1,y0,E+W-x1,y1-y0);cx.globalAlpha=1}
  cx.strokeStyle=cor.forte;cx.setLineDash([5,4]);cx.beginPath();cx.moveTo(mx,C);cx.lineTo(mx,C+H);cx.moveTo(E,my);cx.lineTo(E+W,my);cx.stroke();cx.setLineDash([]);
  if(marcado>=0){cx.beginPath();cx.arc(px(o.x[marcado]),py(o.y[marcado]),7,0,7);cx.fillStyle=cor.foco;cx.fill();cx.lineWidth=2.5;cx.strokeStyle=cor.forte;cx.stroke()}
 }
 const dentro=(x,y)=>x>=E&&x<=E+W&&y>=C&&y<=C+H;
 return{desenhar,denso,fora:X.fora+Y.fora,
  legenda:()=>denso?[...Array(cortes.length+1)].map((_,k)=>{const a=k?cortes[k-1]:1,b=k<cortes.length?cortes[k]-1:max;return{k:classe(a),t:a===b?String(a):a+' a '+b}}):[],
  quadrante:(x,y)=>dentro(x,y)?(y<=py(o.my)?0:2)+(x>=px(o.mx)?1:0):-1,
  perto(x,y){if(denso)return-1;let m=-1,d=144;for(let i=0;i<n;i++){const a=px(o.x[i])-x,b=py(o.y[i])-y,q=a*a+b*b;if(q<d){d=q;m=i}}return m},
  celula(x,y){if(!denso||!dentro(x,y))return null;const i=Math.min(NX-1,Math.floor((x-E)/W*NX)),j=Math.min(NY-1,Math.floor((C+H-y)/H*NY)),c=cel[j*NX+i];return c?{n:c,x:[X.inv(i/NX),X.inv((i+1)/NX)],y:[Y.inv(j/NY),Y.inv((j+1)/NY)]}:null}};
}

// Balão único dos gráficos: segue o ponteiro sobre qualquer elemento com data-dica.
const dica=document.createElement('div');dica.id='dica';dica.hidden=true;document.body.append(dica);
const some=()=>dica.hidden=true;
document.addEventListener('pointermove',e=>{const t=e.target.closest?.('[data-dica]');if(!t)return some();
 dica.textContent=t.dataset.dica;dica.hidden=false;
 dica.style.left=Math.max(4,Math.min(e.clientX+14,innerWidth-dica.offsetWidth-4))+'px';
 dica.style.top=Math.max(4,e.clientY+dica.offsetHeight+20>innerHeight?e.clientY-dica.offsetHeight-12:e.clientY+16)+'px'});
document.addEventListener('scroll',some,true);document.addEventListener('pointerleave',some);
return{calmo,surgir,suave,esmaecer,spearman,dispersao,histograma,caixas,resumo,ordenar,faixas,quantil,jenks,POUCOS};
})();
