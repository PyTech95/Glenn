import { useEffect,useRef,useState } from 'react';
import { Check,Pause,Play } from 'lucide-react';
import { useText } from '../../lib/context';
import { DeviceStack,preloadDevice } from './DeviceStack';
import { useInView,useReducedMotion } from './useInView';

const TIMES=[1500,2300,2000,1300,2300];
const STEPS=[['Ecrã partido','Cracked screen'],['Abrimos e avaliamos','We open and assess it'],['Trocamos a peça','We replace the part'],['Fechamos e testamos','We close and test it'],['Pronto a usar','Ready to use']];
// Labels point at a part while the device is open: side, position in % of the picture, text.
export const REPAIRS=[
 {id:'phone',name:['Telemóvel','Phone'],alt:['Telemóvel com o ecrã partido, aberto e reparado','Phone with a cracked screen, opened and repaired'],labels:[['r',72,1,'Ecrã','Screen'],['l',20,56,'Placa','Board'],['r',73,42,'Bateria','Battery'],['r',79,66,'Tampa','Back cover']]},
 {id:'tablet',name:['Tablet','Tablet'],alt:['Tablet com o ecrã partido, aberto e reparado','Tablet with a cracked screen, opened and repaired'],labels:[['r',73,3,'Ecrã','Screen'],['l',16,56,'Bateria','Battery'],['r',85,37,'Placa','Board'],['r',81,72,'Tampa','Back cover']]},
 {id:'laptop',name:['Portátil','Laptop'],alt:['Portátil com o ecrã partido, aberto e reparado','Laptop with a cracked screen, opened and repaired'],labels:[['l',31,21,'Ecrã','Screen'],['r',80,67,'Teclado','Keyboard'],['r',78,86,'Ventoinha','Fan'],['l',12,84,'Bateria','Battery']]},
 {id:'pc',name:['Computador','Computer'],first:['Não liga','Will not start'],alt:['Computador fixo que não liga, aberto e reparado','Desktop computer that will not start, opened and repaired'],labels:[['r',65,9,'Memória','Memory'],['l',24,53,'Placa gráfica','Graphics card'],['r',37,99,'Painel lateral','Side panel']]},
];

// Shows devices being repaired, one after the other: broken, open, new part, closed, working.
// `only` limits it to some devices; onDevice tells the parent which one is on the bench.
export const RepairStage=({only,eager=false,onDevice})=>{
 const t=useText();const stage=useRef(null);const visible=useInView(stage,{once:false,margin:'0px'});const reduced=useReducedMotion();
 const list=only?REPAIRS.filter(d=>only.includes(d.id)):REPAIRS;
 const [{at,step,round},setPlace]=useState({at:0,step:0,round:0});const [paused,setPaused]=useState(false);
 const running=visible&&!paused&&!reduced;const current=list[at];
 useEffect(()=>{if(!running)return;const id=setTimeout(()=>setPlace(p=>p.step<4?{...p,step:p.step+1}:{at:(p.at+1)%list.length,step:0,round:p.round+1}),TIMES[step]);return()=>clearTimeout(id)},[running,at,step,list.length]);
 useEffect(()=>{if(step===2&&list.length>1)preloadDevice(list[(at+1)%list.length].id)},[at,step]); // eslint-disable-line react-hooks/exhaustive-deps
 useEffect(()=>{onDevice?.(current.id)},[current.id,onDevice]);
 const shown=reduced?2:step;const label=t(...(step===0&&current.first&&!reduced?current.first:STEPS[shown]));
 // The pointer shifts the layers a little, so the depth between the parts can be felt.
 const tilt=e=>{if(reduced||e.pointerType!=='mouse')return;const b=stage.current.getBoundingClientRect();stage.current.style.setProperty('--px',((e.clientX-b.left)/b.width-.5).toFixed(3));stage.current.style.setProperty('--py',((e.clientY-b.top)/b.height-.5).toFixed(3))};
 return <div className="hm-stage-wrap">
    <div className="hm-stage" ref={stage} onPointerMove={tilt} data-step={shown}>
     <div className="hm-lamp" aria-hidden="true"/><div className="hm-shadow" aria-hidden="true"/>
     <div className="hm-box">
     <DeviceStack key={current.id+round} device={current.id} step={shown} alt={t(...current.alt)} eager={eager&&at===0} className="hm-device"/>
     <div className="hm-labels" key={current.id+'labels'} aria-hidden="true">{current.labels.map(([side,x,y,pt,en],i)=><span key={pt} className={`hm-label ${side}`} style={{left:`${x}%`,top:`${y}%`,'--i':i}}>{t(pt,en)}</span>)}</div>
     <span className="hm-done" aria-hidden="true"><Check size={30} strokeWidth={3}/></span>
     </div>
    </div>
    <div className="hm-status" aria-hidden="true"><strong key={label}>{label}</strong><span className="hm-ticks">{STEPS.map((s,i)=><i key={s[0]} className={i<=shown?'on':''}/>)}</span></div>
    <div className="hm-tabs" role="group" aria-label={t('Escolher equipamento','Choose a device')}>
     {list.length>1&&list.map((d,i)=><button type="button" key={d.id} data-testid={`hero-device-${d.id}`} aria-pressed={i===at} className={i===at?'on':''} onClick={()=>setPlace(p=>({at:i,step:0,round:p.round+1}))}>{t(...d.name)}</button>)}
     {!reduced&&<button type="button" className="hm-pause" data-testid="hero-pause" onClick={()=>setPaused(p=>!p)} aria-label={paused?t('Continuar a animação','Play animation'):t('Parar a animação','Pause animation')}>{paused?<Play size={17}/>:<Pause size={17}/>}</button>}
    </div>
 </div>;
};
