import { useEffect,useRef,useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight,ScanLine,BatteryCharging,PlugZap,Camera,Droplets,Cpu } from 'lucide-react';
import { useSite,useText,localPath } from '../../lib/context';
import { DeviceStack } from './DeviceStack';
import { useInView,useReducedMotion } from './useInView';

// slug, icon, names, answer, how the phone is shown and where the ring goes (% of the picture)
const PROBLEMS=[
 ['ecra',ScanLine,'Ecrã partido','Cracked screen','O vidro rachou, o toque falha ou há linhas na imagem.','The glass cracked, touch fails or there are lines on the picture.',{step:0},[60,36]],
 ['bateria',BatteryCharging,'Bateria fraca','Weak battery','Não chega ao fim do dia ou desliga-se sozinho.','It does not last the day or switches off by itself.',{step:1},[60,58]],
 ['conector-carga',PlugZap,'Não carrega','Will not charge','O cabo só funciona numa posição ou nem reage.','The cable only works in one position, or nothing happens.',{step:1},[30,71]],
 ['camera',Camera,'Câmara com defeito','Faulty camera','Fotografias desfocadas, manchas ou imagem preta.','Blurred photos, spots or a black picture.',{step:1},[62,31]],
 ['danos-agua',Droplets,'Apanhou água','Got wet','Desligue-o, não o carregue e traga-o depressa.','Switch it off, do not charge it and bring it in quickly.',{step:1,water:true},null],
 ['software',Cpu,'Lento ou bloqueado','Slow or frozen','Reinicia sozinho, não atualiza ou as apps fecham.','It restarts by itself, will not update or apps keep closing.',{step:4,busy:true},null],
];
export const Problems=()=>{
 const {lang}=useSite();const t=useText();const box=useRef(null);const visible=useInView(box,{once:false,margin:'-15% 0px -15% 0px'});const reduced=useReducedMotion();
 const [at,setAt]=useState(0);const [touched,setTouched]=useState(false);
 useEffect(()=>{if(!visible||touched||reduced)return;const id=setTimeout(()=>setAt(a=>(a+1)%PROBLEMS.length),2900);return()=>clearTimeout(id)},[at,visible,touched,reduced]);
 const choose=i=>{setTouched(true);setAt(i)};const [slug,,,,,,view,ring]=PROBLEMS[at];
 return <div className="hm-problems" ref={box} onPointerLeave={()=>setTouched(false)}>
  <div className="hm-problem-list">{PROBLEMS.map(([id,Icon,pt,en,desc,descEn],i)=><Link key={id} data-testid={`repair-${id}`} className={i===at?'on':''} to={localPath(id==='software'?'/orcamento':'/reparacao-iphone/'+id,lang)} state={{context:{device:'iPhone',issue:pt}}} onPointerEnter={e=>e.pointerType==='mouse'&&choose(i)} onFocus={()=>choose(i)}><Icon size={24} strokeWidth={1.7} aria-hidden="true"/><span><strong>{t(pt,en)}</strong><span>{t(desc,descEn)}</span></span><ArrowUpRight size={19} aria-hidden="true"/></Link>)}</div>
  <div className="hm-problem-stage" data-problem={slug} aria-hidden="true"><div className="hm-mat"/><div className="hm-lamp"/>
   <DeviceStack device="phone" step={view.step} sizes="(max-width:1023px) 80vw, 560px"/>
   {ring&&<span className="hm-ring" key={slug} style={{left:`${ring[0]}%`,top:`${ring[1]}%`}}/>}
   {view.water&&<span className="hm-water">{[18,30,41,52,63,74,36,58].map((x,i)=><i key={i} style={{left:`${x}%`,'--i':i}}/>)}</span>}
   {view.busy&&<span className="hm-busy"/>}
  </div>
 </div>;
};
