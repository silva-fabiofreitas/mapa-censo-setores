// Gráficos de distribuição em HTML e CSS. Não conhecem os dados do Censo: recebem valores e devolvem a figura.
const Graficos=(()=>{
const esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const quantil=(v,q)=>v[Math.min(v.length-1,Math.floor(v.length*q))];
// Passo redondo (1, 2 ou 5 vezes uma potência de 10) para caber em cerca de n partes.
const passo=(largura,n)=>{const b=largura/n||1,p=10**Math.floor(Math.log10(b)),r=b/p;return(r<=1?1:r<=2?2:r<=5?5:10)*p};
const redondo=x=>+x.toPrecision(12);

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
 const barras=F.map(f=>{const c=Array(o.classes).fill(0);for(const x of f.v)c[o.classe(x)]++;
  return`<div class="h-col" data-dica="${esc(nome(f)+'\n'+num(f.v.length)+' setores ('+pct(f)+')')}"><div class="h-barra" style="height:${f.v.length/topo*100}%">${c.map((q,k)=>q?`<i style="flex:${q};background:${o.cor(k)}"></i>`:'').reverse().join('')}</div></div>`}).join('');
 const grade=Array.from({length:Math.round(topo/sy)+1},(_,i)=>`<span style="bottom:${i*sy/topo*100}%"><b>${num(i*sy)}</b></span>`).join('');
 const salto=Math.max(1,Math.ceil(n/4)),marcas=[];for(let i=0;i<n;i+=salto)if(n-i>=salto*.6)marcas.push([i,o.fmt(redondo(lo+i*(hi-lo)/n))]);marcas.push([n,o.fmt(hi)+(mais?' ou mais':'')]);
 const refs=o.refs.filter(r=>isFinite(r.v));
 el.innerHTML=`<div class="leg">${refs.map(r=>`<span><i style="background:${r.cor}"></i>${esc(r.t)}: <strong>${esc(o.fmt(r.v))}</strong></span>`).join('')}</div>`
  +`<div role="img" aria-label="${esc(o.rotulo)}"><p class="h-eixo">Número de setores</p><div class="h-area"><div class="h-grade">${grade}</div><div class="h-cols">${barras}${refs.map(r=>`<em style="left:${pos(r.v)}%;background:${r.cor}"></em>`).join('')}</div></div>`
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
  return`<${tag} class="c-lin"${o.clicavel?` type="button" data-m="${esc(g.k)}"`:''} data-dica="${esc(txt)}"><span>${esc(g.nome)}${peq?` <small>${g.n} ${g.n===1?'setor':'setores'}</small>`:''}</span><span class="c-fig" aria-hidden="true">${grade}${risco}${fig}</span><b>${esc(o.fmt(m))}</b></${tag}>`};
 el.innerHTML=`<div class="c-lin c-eixo" aria-hidden="true"><span></span><span class="c-fig">${T.map((t,i)=>i&&i<T.length-1&&i!==T.length-1>>1?'':`<b class="${i===0?'ini':i===T.length-1?'fim':'extra'}" style="left:${x(t)}%">${esc(o.fmt(t))}</b>`).join('')}</span><b>Mediana</b></div><div role="group" aria-label="${esc(o.rotulo)}">${V.map(linha).join('')}</div>`
  +tabela([o.grupo,'Setores','5%','25%','Mediana','75%','95%'],V.map(g=>[g.nome,g.n,...g.q.map(o.fmt)]));
}

// Balão único dos gráficos: segue o ponteiro sobre qualquer elemento com data-dica.
const dica=document.createElement('div');dica.id='dica';dica.hidden=true;document.body.append(dica);
const some=()=>dica.hidden=true;
document.addEventListener('pointermove',e=>{const t=e.target.closest?.('[data-dica]');if(!t)return some();
 dica.textContent=t.dataset.dica;dica.hidden=false;
 dica.style.left=Math.max(4,Math.min(e.clientX+14,innerWidth-dica.offsetWidth-4))+'px';
 dica.style.top=Math.max(4,e.clientY+dica.offsetHeight+20>innerHeight?e.clientY-dica.offsetHeight-12:e.clientY+16)+'px'});
document.addEventListener('scroll',some,true);document.addEventListener('pointerleave',some);
return{histograma,caixas,resumo,ordenar,faixas,quantil,POUCOS};
})();
