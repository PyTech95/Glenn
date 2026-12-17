import { useState } from 'react';
import { Check } from 'lucide-react';
import { useSite,useText,pageText } from '../../lib/context';
import { ContactActions } from '../ContactActions';
import { RepairStage } from './RepairStage';

export const Hero=()=>{
 const {lang,pages}=useSite();const t=useText();const [device,setDevice]=useState('phone');const shop=pages.find(p=>p.kind==='location'&&p.physical);
 // The word for the device on the bench lights up in the heading.
 const word=(id,pt,en)=><span className={`hm-word ${device===id?'on':''}`}>{t(pt,en)}</span>;
 return <section className="hm-hero" data-testid="home-hero">
  <div className="hm-mat" aria-hidden="true"/>
  <div className="container hm-hero-grid">
   <div className="hm-hero-copy">
    <h1 data-testid="hero-title">{t('Reparação de ','Repair for ')}{word('phone','telemóveis','phones')}, {word('tablet','tablets','tablets')}, {word('laptop','portáteis','laptops')} {t('e ','and ')}{word('pc','computadores','computers')}</h1>
    <p className="hm-lead" data-testid="hero-description">{t('Ecrã partido, bateria fraca, vírus ou um equipamento que não liga? Diga-nos o que aconteceu e receba um orçamento antes de qualquer reparação.','Cracked screen, weak battery, viruses or a device that will not start? Tell us what happened and get a quote before any repair.')}</p>
    <ContactActions id="hero"/>
    <ul className="hm-facts" data-testid="hero-assurances">
     <li><Check size={17}/>{t('Orçamento antes de reparar','Quote before repair')}</li>
     {shop&&<li><Check size={17}/>{t('Loja em ','Shop in ')}{shop.place||shop.municipality}</li>}
     {shop?.hours&&<li><Check size={17}/>{pageText(shop,'hours',lang)}</li>}
    </ul>
   </div>
   <RepairStage eager onDevice={setDevice}/>
  </div>
 </section>;
};
