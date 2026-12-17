import { useEffect,useRef,useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { useSite,useText,localPath } from '../../lib/context';
import { track } from '../../lib/api';
import { DeviceStack } from './DeviceStack';
import { useInView,useReducedMotion } from './useInView';

const TILES=[
 ['reparacao-iphone','phoneReady','iPhone','iPhone','Ecrã, bateria, câmara e carga','Screen, battery, camera and charging','tall'],
 ['reparacao-portatil','notebook','Portátil','Laptop','Lento, quente ou com o ecrã partido','Slow, hot or with a cracked screen','wide'],
 ['reparacao-smartphone','android','Smartphone Android','Android phone','Vidro, bateria, conector e software','Glass, battery, connector and software','tall'],
 ['reparacao-tablet','tabletReady','Tablet','Tablet','Vidro, imagem e bateria','Glass, display and battery',''],
 ['reparacao-computador','pcReady','Computador','Computer','Não liga, falha ou ficou lento','Will not start, crashes or got slow',''],
 ['reparacao-macbook','laptopReady','MacBook','MacBook','Teclado, bateria, ecrã e líquidos','Keyboard, battery, screen and spills','wide'],
 ['reparacao-outros','other','Consolas e relógios','Consoles and watches','Pergunte-nos se tem reparação','Ask us whether it can be repaired','wide'],
];
const Tile=({item,page})=>{
 const [slug,device,pt,en,desc,descEn,shape]=item;const {lang}=useSite();const t=useText();const ref=useRef(null);const reduced=useReducedMotion();
 // The parts are apart until the tile is on screen; then the device puts itself together. Hover opens it again.
 const seen=useInView(ref,{margin:'0px 0px -25% 0px'});const [over,setOver]=useState(false);const [ready,setReady]=useState(false);
 useEffect(()=>{if(!seen)return;const id=setTimeout(()=>setReady(true),reduced?0:160);return()=>clearTimeout(id)},[seen,reduced]);
 const open=!reduced&&(!ready||over);
 return <Link ref={ref} className={`hm-tile ${shape} ${device}`} data-testid={`device-${slug}`} to={localPath(page?'/'+slug:'/orcamento',lang)} onClick={()=>track('device_selected',{device:page?.device||pt})} onPointerEnter={e=>e.pointerType==='mouse'&&setOver(true)} onPointerLeave={()=>setOver(false)} onFocus={()=>setOver(true)} onBlur={()=>setOver(false)}>
  <span className="hm-tile-text"><strong>{t(pt,en)}</strong><span>{t(desc,descEn)}</span></span><ArrowUpRight className="hm-tile-go" size={20} aria-hidden="true"/>
  <DeviceStack device={device} step={open?1:0} spread={shape==='tall'?.85:.6} sizes="(max-width:767px) 70vw, 420px"/>
 </Link>;
};
export const Devices=()=>{const {pages}=useSite();return <div className="hm-tiles">{TILES.map(item=><Tile key={item[0]} item={item} page={pages.find(p=>p.slug===item[0])}/>)}</div>};
