import { useSite } from '../../lib/context';

// Every device is a set of pictures taken with the same camera, one per layer. Moving a layer up or down
// on the page therefore looks exactly like taking the device apart. Offsets are percentages of the picture.
// when: 'old' leaves during the repair, 'new' arrives during the repair, 'lit' appears once it works again.
const SCREEN={away:[30,-46],from:[-30,-46]};
export const DEVICES={
 phone:[{src:'phone-back',open:[0,21]},{src:'phone-inside',open:[0,0]},{src:'phone-broken',when:'old',open:[0,-23],...SCREEN},{src:'phone-screen',when:'new',open:[0,-23],...SCREEN}],
 tablet:[{src:'tablet-back',open:[0,21]},{src:'tablet-inside',open:[0,0]},{src:'tablet-broken',when:'old',open:[0,-23],...SCREEN},{src:'tablet-screen',when:'new',open:[0,-23],...SCREEN}],
 laptop:[{src:'laptop-lid',open:[0,4]},{src:'laptop-broken',when:'old',open:[1.2,-12],away:[26,-40],from:[-26,-40]},{src:'laptop-screen',when:'new',open:[1.2,-12],away:[26,-40],from:[-26,-40]},{src:'laptop-base',open:[0,21]},{src:'laptop-deck',open:[0,4]}],
 pc:[{src:'pc-case-off',open:[8,0]},{src:'pc-case',when:'lit',open:[8,0]},{src:'pc-ram-off',when:'old',open:[2,-22],away:[10,-44],from:[-10,-44]},{src:'pc-ram',when:'new',open:[2,-22],away:[10,-44],from:[-10,-44]},{src:'pc-gpu-off',when:'old',open:[-14,10],away:[-40,24],from:[-34,-8]},{src:'pc-gpu',when:'new',open:[-14,10],away:[-40,24],from:[-34,-8]},{src:'pc-panel',open:[-27,17]}],
 android:[{src:'android-back',open:[0,21]},{src:'android-inside',open:[0,0]},{src:'android-screen',open:[0,-23]}],
 notebook:[{src:'notebook-lid',open:[0,4]},{src:'notebook-screen',open:[-1.2,-12]},{src:'notebook-base',open:[0,21]},{src:'notebook-deck',open:[0,4]}],
 disk:[{src:'disk-base',open:[0,20]},{src:'disk-disk',open:[0,2]},{src:'disk-arm',open:[0,-9]},{src:'disk-cover',open:[0,-25]}],
 other:[{src:'other-all',open:[0,0]}],
};
// The finished devices, without the parts that only matter during the repair.
DEVICES.phoneReady=DEVICES.phone.filter(l=>l.when!=='old').map(l=>({...l,when:undefined}));
DEVICES.tabletReady=DEVICES.tablet.filter(l=>l.when!=='old').map(l=>({...l,when:undefined}));
DEVICES.laptopReady=DEVICES.laptop.filter(l=>l.when!=='old').map(l=>({...l,when:undefined}));
DEVICES.pcReady=DEVICES.pc.filter(l=>l.when!=='old'&&l.src!=='pc-case-off').map(l=>({...l,when:undefined}));

// Steps of a repair: 0 broken, 1 open, 2 new part, 3 closing, 4 working.
const pose=(layer,step)=>{
 const open=step===1||step===2;
 if(layer.when==='old')return step===0?[0,0,1]:step===1?[...layer.open,1]:[...layer.away,0];
 if(layer.when==='new')return step<2?[...layer.from,0]:step===2?[...layer.open,1]:[0,0,1];
 if(layer.when==='lit')return [...(open?layer.open:[0,0]),step>=3?1:0];
 return open?[...layer.open,1]:[0,0,1];
};
export const picture=src=>`/images/devices/${src}.webp`;
export const preloadDevice=device=>(DEVICES[device]||[]).forEach(({src})=>{const image=new Image();image.sizes='(max-width:767px) 92vw, 640px';image.srcset=`/images/devices/${src}-640.webp 640w, ${picture(src)} 1100w`});

export const DeviceStack=({device,step=0,alt,eager=false,sizes='(max-width:767px) 92vw, 640px',spread=1,className=''})=>{
 useSite();
 return <div className={`dv ${className}`} role={alt?'img':undefined} aria-label={alt||undefined} aria-hidden={alt?undefined:true} data-step={step}>
  {DEVICES[device].map((layer,i)=>{const [x,y,o]=pose(layer,step);return <img key={layer.src} className="dv-layer" alt="" width="1100" height="1100" src={picture(layer.src)} srcSet={`/images/devices/${layer.src}-640.webp 640w, ${picture(layer.src)} 1100w`} sizes={sizes} loading={eager?'eager':'lazy'} fetchPriority={eager&&i<3?'high':undefined} decoding="async" draggable="false" style={{'--x':`${x*spread}%`,'--y':`${y*spread}%`,'--o':o,'--i':i}}/>})}
 </div>;
};
