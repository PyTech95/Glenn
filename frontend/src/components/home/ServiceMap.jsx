import { useRef,useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useSite,useText,localPath } from '../../lib/context';
import { useInView } from './useInView';
import map from '../../lib/map.json';

const [SX,SY]=map.shop;
const NAMES={lisboa:[-14,30,1],sintra:[0,-14,1],cascais:[-4,40,0],mafra:[0,-14,0],'torres-vedras':[0,-16,1],loures:[-30,-12,0],setubal:[10,-16,1],santarem:[-40,36,1],almada:[-16,34,0],montijo:[52,-12,0],benavente:[20,-18,1],alenquer:[0,-18,0],coruche:[-20,-18,0],lourinha:[26,-18,0]};
// Municipality outlines come from the official map of Portugal; every dot is a place with its own page.
export const ServiceMap=()=>{
 const {lang,pages}=useSite();const t=useText();const go=useNavigate();const ref=useRef(null);const seen=useInView(ref,{margin:'0px 0px -22% 0px'});const [over,setOver]=useState(null);
 const published=new Set(pages.filter(p=>p.kind==='municipality').map(p=>p.slug));
 return <div className={`hm-map ${seen?'live':''}`} ref={ref}>
  <svg viewBox="0 0 1000 1000" aria-hidden="true">
   <defs><clipPath id="hm-round"><circle cx={SX} cy={SY} r={50*map.km}/></clipPath></defs>
   <g clipPath="url(#hm-round)"><rect width="1000" height="1000" className="hm-sea"/>
    {map.shapes.map((s,i)=><path key={i} d={s.d} className={s.slug?`hm-area ${over?.slug===s.slug?'on':''}`:'hm-land'} onPointerEnter={s.slug?()=>setOver(s):undefined} onPointerLeave={s.slug?()=>setOver(null):undefined} onClick={s.slug&&published.has(s.slug)?()=>go(localPath('/'+s.slug,lang)):undefined}/>)}
    {map.dots.map(([x,y],i)=><circle key={i} cx={x} cy={y} r="3.6" className="hm-dot" style={{'--d':`${Math.round(Math.hypot(x-SX,y-SY)*2.4)}ms`}}/>)}
   </g>
   {[10,25,50].map(km=><g key={km} className="hm-radius"><circle cx={SX} cy={SY} r={km*map.km} pathLength="1"/><text x={SX} y={SY-km*map.km+(km===50?30:-9)}>{km} km</text></g>)}
   <circle cx={SX} cy={SY} r="14" className="hm-pulse"/><circle cx={SX} cy={SY} r="9" className="hm-shop"/>
   {map.shapes.filter(s=>NAMES[s.slug]).map(s=>{const [dx,dy,main]=NAMES[s.slug];return <text key={s.slug} className={`hm-name ${main?'main':''}`} x={s.at[0]+dx} y={s.at[1]+dy}>{s.name}</text>})}
   <text className="hm-name shop" x={SX+22} y={SY+8}>{t('Loja em Alverca','Alverca shop')}</text>
  </svg>
  <p className="hm-map-note" aria-hidden="true">{over?`${over.name}: ${over.km} km`:t('Cada ponto é uma localidade que atendemos.','Every dot is a place we serve.')}</p>
 </div>;
};
