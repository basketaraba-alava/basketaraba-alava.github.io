import {r as React,j as h} from './vendor.js';
const FVB='https://basketbasko.com/es/';
const live=FVB+'live-match-list/';
const groups=FVB+'competicion-esf/';
const families=[['junior','Júnior'],['cadete','Cadete'],['primera','Primera Nacional'],['segunda','Segunda Nacional']];
const family=g=>g.name.startsWith('Primera Nacional')?'primera':g.name.startsWith('Segunda Nacional')?'segunda':g.name.startsWith('Júnior')?'junior':'cadete';
const labels={2881:'Femenina · Grupo A',2882:'Femenina · Grupo B'};
const teamLabel=g=>labels[g.id]??g.name.replace(/^(?:(?:Primera|Segunda) Nacional|Júnior|Cadete) (.)/,(_,c)=>c.toUpperCase());
const fmtDate=new Intl.DateTimeFormat('es-ES',{weekday:'short',day:'numeric',month:'short',timeZone:'Europe/Madrid'});
const fmtStamp=new Intl.DateTimeFormat('es-ES',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Madrid'});
const hoy=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Madrid'}).format(new Date());
const pretty=d=>d?fmtDate.format(new Date(d.slice(0,10)+'T12:00:00Z')):'';
const official=(href,text)=>h.jsx('a',{href,target:'_blank',rel:'noopener noreferrer',children:text});
const pickRound=g=>{
  const now=hoy();
  const next=g.rounds.flatMap(r=>r.matches.filter(m=>m[7]!=='1'&&m[1]?.slice(0,10)>=now).map(m=>[m[1],r.n])).sort((a,b)=>a[0].localeCompare(b[0]));
  return next[0]?.[1]??g.rounds.at(-1)?.n;
};
function Partidos({round}){
 if(!round)return h.jsx('p',{className:'empty',children:'No hay partidos publicados para esta jornada.'});
 const games=[...round.matches].sort((a,b)=>(a[1]||'').localeCompare(b[1]||''));
 return h.jsx('ul',{className:'lv-games',children:games.map(([id,date,home,away,venue,ph,pa,state])=>{
   const final=state==='1'&&ph!=null&&pa!=null;
   return h.jsxs('li',{children:[h.jsxs('div',{className:'lv-match-meta',children:[h.jsx('span',{className:'lv-status',children:final?'Final':date?.slice(0,10)>=hoy()?'Programado':'Sin resultado'}),date&&h.jsx('span',{children:`${pretty(date)} · ${date.slice(11,16)}`})]}),h.jsxs('div',{className:'lv-match',children:[h.jsx('strong',{children:home}),h.jsx('span',{children:final?`${ph} - ${pa}`:'vs.'}),h.jsx('strong',{children:away})]}),h.jsxs('div',{className:'lv-match-meta',children:[h.jsx('span',{children:venue||'Pabellón por confirmar'}),final&&official(FVB+'match/?id='+encodeURIComponent(id)+'&tab=0','Ficha oficial')]})]},id);
 })});
}
function Tabla({rows}){
 if(!rows.length)return h.jsx('p',{className:'empty',children:'Todavía no hay clasificación publicada.'});
 const cols=['#','Equipo','PJ','PG','PP','Pts'];
 return h.jsx('div',{className:'lv-table',children:h.jsxs('table',{children:[h.jsx('thead',{children:h.jsx('tr',{children:cols.map(c=>h.jsx('th',{scope:'col',children:c},c))})}),h.jsx('tbody',{children:rows.map((x,i)=>h.jsx('tr',{className:i<2?'lv-leader':undefined,children:x.map((v,k)=>k===1?h.jsx('th',{scope:'row',children:v},k):h.jsx('td',{children:v},k))},x[1]))})]})});
}
export function LigaVasca(){
 const panel=React.useRef(null);
 React.useLayoutEffect(()=>{
  if(location.hash!=='#liga-vasca')return;
  const jump=requestAnimationFrame(()=>panel.current?.scrollIntoView({block:'start',behavior:'instant'}));
  return ()=>cancelAnimationFrame(jump);
 },[]);
 const [data,setData]=React.useState(null),[err,setErr]=React.useState(false),[idx,setIdx]=React.useState(null),[series,setSeries]=React.useState('junior'),[view,setView]=React.useState('games'),[r,setR]=React.useState(null);
 React.useEffect(()=>{const controller=new AbortController();fetch(new URL('./competiciones-vascas-data.json',import.meta.url),{cache:'no-cache',signal:controller.signal}).then(res=>{if(!res.ok)throw new Error('Datos no disponibles');return res.json()}).then(d=>{if(!d.groups?.length)throw new Error('Sin grupos');setData(d)}).catch(e=>{if(e.name!=='AbortError')setErr(true)});return()=>controller.abort()},[]);
 const available=data?.groups.filter(x=>family(x)===series)??[];
 const g=available.find(x=>x.id===idx)??available[0], n=g&&(r??pickRound(g)), round=g?.rounds.find(x=>x.n===n);
 const modes=[['games','Jornadas'],['table','Clasificación'],['live','En directo']];
 return h.jsxs('section',{className:'lv',ref:panel,id:'liga-vasca-panel','aria-labelledby':'lv-heading',children:[
  h.jsxs('header',{className:'lv-head',children:[h.jsx('div',{className:'lv-kicker',children:'BASKETBASKO · COMPETICIÓN'}),h.jsx('h2',{id:'lv-heading',children:'Liga Vasca'}),h.jsx('p',{children:'Júnior, cadete, Primera Nacional y Segunda Nacional.'}),data&&h.jsx('p',{className:'lv-date',children:`Temporada ${data.season} · Datos revisados el ${fmtStamp.format(new Date(data.checkedAt))}`})]}),
  h.jsx('div',{className:'lv-modes',role:'group','aria-label':'Competición',children:families.map(([id,label])=>h.jsx('button',{type:'button','aria-pressed':series===id,onClick:()=>{setSeries(id);setIdx(null);setR(null)},children:label},id))}),
  h.jsx('div',{className:'lv-modes',role:'group','aria-label':'Vista de Liga Vasca',children:modes.map(([id,label])=>h.jsx('button',{type:'button','aria-pressed':view===id,onClick:()=>setView(id),children:label},id))}),
  view==='live'?h.jsxs('div',{className:'lv-live',children:[h.jsx('h3',{children:'Marcadores en directo'}),h.jsx('p',{children:'La Federación Vasca publica el marcador en vivo cuando el partido tiene seguimiento activo. Si no aparece allí, el horario no confirma que haya marcador en directo.'}),official(live,'Ver directos de Basketbasko ↗')]}):!g?h.jsxs('p',{className:'empty',role:'status',children:[err?'No se han podido cargar los datos. ':'Cargando Liga Vasca… ',err&&official(groups,'Ver competiciones oficiales')]}):h.jsxs(React.Fragment,{children:[
   h.jsxs('div',{className:'lv-filters',children:[h.jsxs('label',{children:['Categoría',h.jsx('select',{value:g.id,onChange:e=>{setIdx(Number(e.target.value));setR(null)},children:available.map(x=>h.jsx('option',{value:x.id,children:teamLabel(x)},x.id))})]}),view==='games'&&h.jsxs('label',{children:['Jornada',h.jsx('select',{value:n??'',onChange:e=>setR(e.target.value),children:g.rounds.map(x=>h.jsx('option',{value:x.n,children:`Jornada ${x.n}`},x.n))})]})]}),
   view==='table'?h.jsx(Tabla,{rows:g.standing}):h.jsx(Partidos,{round}),
   h.jsx('p',{className:'lv-source',children:official(FVB+'group/?id='+g.id,'Ver esta competición en Basketbasko ↗')})
  ]})]});
}
