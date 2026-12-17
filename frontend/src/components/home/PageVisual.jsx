import { useEffect,useState } from 'react';
import { RepairStage } from './RepairStage';
import { DeviceStack } from './DeviceStack';
import { SCENES } from './DataScenes';
import '../../home.css';

const BENCH={iPhone:['phone'],Smartphone:['phone'],Tablet:['tablet'],MacBook:['laptop'],'Portátil':['laptop'],Computador:['pc']};
// Picture at the top of a service or location page: the device the page is about, being repaired.
export const PageVisual=({page})=>{
 const [live,setLive]=useState(false);useEffect(()=>{const id=setTimeout(()=>setLive(true),300);return()=>clearTimeout(id)},[]);
 const Scene=SCENES[page.slug];
 if(Scene)return <div className={`hm-page-scene hm-data ${page.slug} ${live?'live':''}`} aria-hidden="true"><span className="hm-scene"><Scene seen={live}/></span></div>;
 if(page.device==='Outros dispositivos')return <div className="hm-page-scene" aria-hidden="true"><div className="hm-lamp"/><DeviceStack device="other" className="hm-device" eager/></div>;
 return <RepairStage only={BENCH[page.device]} eager/>;
};
