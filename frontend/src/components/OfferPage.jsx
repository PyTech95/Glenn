import { ArrowUpRight, Phone } from 'lucide-react';
import { useSite, useText, pageText } from '../lib/context';
import { track } from '../lib/api';
import { Breadcrumb } from './Layout';
import { FAQs } from './Sections';
import { Prose } from './Prose';

// Page for something sold in the shop (not a repair): a campaign page without a device. It leads to the shop, not to the repair quote form.
export const OfferPage=({page})=>{
 const {lang,pages,settings}=useSite();const t=useText();const title=pageText(page,'title',lang);
 const shop=pages.find(p=>p.kind==='location'&&p.physical);const phone=shop?.phone||settings.phone;
 const map=shop&&(shop.maps_url||'https://www.google.com/maps/search/?api=1&query='+encodeURIComponent('Glenntek '+shop.address));
 return <><section className="page-hero service-hero hm hm-page"><div className="hm-mat" aria-hidden="true"/><div className="container"><Breadcrumb items={[{label:title}]}/><div className="hm-page-grid offer-grid"><div className="page-heading"><h1 data-testid="content-page-title">{title}</h1><p data-testid="content-page-intro">{pageText(page,'intro',lang)}</p>{phone&&<div className="contact-actions"><a className="btn btn-primary" data-testid="offer-phone" href={`tel:${phone.replace(/\s/g,'')}`} onClick={()=>track('phone_click',{service:page.service})}><Phone size={16}/><span>{t('Ligar para a loja','Call the shop')}</span></a></div>}</div>
 {shop&&<div className="offer-shop" data-testid="offer-shop"><h2>{t('Onde estamos','Where to find us')}</h2><p>{shop.address}</p>{phone&&<p>{phone}</p>}<p>{pageText(shop,'hours',lang)}</p><a href={map} target="_blank" rel="noopener noreferrer" className="text-link" data-testid="offer-directions">{t('Obter direções','Get directions')}<ArrowUpRight size={15}/></a></div>}</div></div></section>
 <section className="section container"><div className="offer-text"><Prose text={pageText(page,'content',lang)}/></div></section>
 {page.faqs?.length>0&&<section className="section soft-section"><div className="container"><FAQs items={page.faqs} id="offer-faq"/></div></section>}</>;
};
