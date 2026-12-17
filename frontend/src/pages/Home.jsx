import { useRef } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight,Check,MessageCircle } from 'lucide-react';
import { useSite,useText,localPath } from '../lib/context';
import { ContactActions } from '../components/ContactActions';
import { LocationSearch,FAQs,BlogGrid } from '../components/Sections';
import { QuoteForm } from '../components/QuoteForm';
import { MEDIA } from '../lib/media';
import { Hero } from '../components/home/Hero';
import { Devices } from '../components/home/Devices';
import { Problems } from '../components/home/Problems';
import { DataScenes } from '../components/home/DataScenes';
import { ServiceMap } from '../components/home/ServiceMap';
import { Steps } from '../components/home/Steps';
import { useInView } from '../components/home/useInView';
import '../home.css';

const Heading=({id,title,text,to,link})=><div className="hm-heading"><div><h2 data-testid={`${id}-title`}>{title}</h2>{text&&<p>{text}</p>}</div>{to&&<Link className="hm-more" data-testid={`${id}-link`} to={to}>{link}<ArrowUpRight size={18}/></Link>}</div>;
const Bench=()=>{
 const {lang}=useSite();const t=useText();const ref=useRef(null);const seen=useInView(ref,{margin:'0px 0px -25% 0px'});
 return <section className={`hm-bench container ${seen?'live':''}`} ref={ref}>
  <div className="hm-photos"><figure><img loading="lazy" src="/images/repair-hero.webp" width="1264" height="848" alt={t('Técnico a reparar um telemóvel aberto sobre um tapete verde','Technician repairing an open phone on a green mat')}/></figure><figure><img loading="lazy" src={MEDIA.workshop} width="850" height="478" alt={t('Troca do ecrã de um telemóvel, com as peças ao lado','Replacing a phone screen, with the parts laid out')}/></figure><figure><img loading="lazy" src={MEDIA.phone} width="680" height="454" alt={t('Interior de um telemóvel com a bateria e a placa à vista','Inside of a phone with the battery and board visible')}/></figure></div>
  <div className="hm-bench-copy"><h2 data-testid="why-title"><span>{t('Primeiro percebemos a avaria.','First we understand the fault.')}</span> <span>{t('Só depois reparamos.','Only then do we repair it.')}</span></h2>
   <dl>{[['O preço vem antes','The price comes first','Conhece o valor e as condições antes de decidir. Se não compensar reparar, dizemos-lhe.','You know the price and conditions before you decide. If a repair is not worth it, we tell you.'],['Fala com quem repara','Talk to the people who repair','WhatsApp, telefone, email ou na loja: escolha o que lhe der mais jeito.','WhatsApp, phone, email or at the shop: choose whatever suits you.'],['Os seus dados são seus','Your data stays yours','Nunca pedimos palavras-passe pelo formulário e aconselhamos sempre uma cópia de segurança.','We never ask for passwords in the form and always advise a backup.']].map(([pt,en,desc,descEn])=><div key={pt}><dt>{t(pt,en)}</dt><dd>{t(desc,descEn)}</dd></div>)}</dl>
   <Link data-testid="home-about-link" className="hm-more" to={localPath('/sobre-nos',lang)}>{t('Conheça a Glenntek','Meet Glenntek')}<ArrowUpRight size={18}/></Link></div>
 </section>;
};

export default function Home(){
 const {lang,pages}=useSite();const t=useText();const reviews=pages.filter(p=>p.kind==='review'&&p.verified);
 return <div className="hm">
  <Hero/>
  <section className="container hm-section"><Heading id="devices" title={t('O que precisa de reparar?','What needs repairing?')} to={localPath('/reparacoes',lang)} link={t('Todas as reparações','All repairs')}/><Devices/></section>
  <section className="container hm-section"><Heading id="repairs" title={t('O que deixou de funcionar?','What stopped working?')} text={t('Escolha o problema e veja onde está a avaria.','Pick the problem and see where the fault is.')}/><Problems/></section>
  <section className="container hm-section" id="dados"><Heading id="data-services" title={t('Transferir, limpar ou recuperar os seus dados','Move, clean up or recover your data')} text={t('Para telemóveis, tablets, computadores e discos externos.','For phones, tablets, computers and external drives.')}/><DataScenes/></section>
  <Bench/>
  <section className="container hm-section"><Heading id="how" title={t('Da avaria ao equipamento pronto','From fault to finished repair')} to={localPath('/como-funciona',lang)} link={t('Como funciona','How it works')}/><Steps/></section>
  <section className="hm-near"><div className="container hm-near-grid"><div className="hm-near-copy"><h2 data-testid="home-location-title">{t('Reparação perto de\u00a0si, num raio de 50\u00a0km','Repair near you, within 50 km')}</h2><p>{t('Recebemos equipamentos de toda a Grande Lisboa, do Oeste e do Ribatejo na loja de Alverca. Procure a sua localidade para ver a distância e o caminho.','We receive devices from Greater Lisbon, the Oeste and the Ribatejo at the Alverca shop. Search for your town to see the distance and the route.')}</p><LocationSearch/><Link className="hm-more" data-testid="home-locations-link" to={localPath('/localizacoes',lang)}>{t('Ver todos os concelhos','See all municipalities')}<ArrowUpRight size={18}/></Link></div><ServiceMap/></div></section>
  {reviews.length>0&&<section className="container hm-section"><Heading id="reviews" title={t('O que dizem os clientes','What customers say')}/><div className="review-grid">{reviews.map(r=><blockquote data-testid={`review-${r.id}`} key={r.id}><span>{'★'.repeat(r.rating)}</span><p>{lang==='en'?(r.content_en||r.content):r.content}</p><cite>{r.review_author}</cite><a href={r.source_url} data-testid={`review-source-${r.id}`} target="_blank" rel="noopener noreferrer">{t('Ver avaliação original','View original review')}</a></blockquote>)}</div></section>}
  <section className="section quote-section"><div className="container quote-layout"><div className="quote-intro"><h2 data-testid="home-quote-title">{t('Peça o seu orçamento','Request your quote')}</h2><p>{t('Diga-nos o que precisa e como prefere ser contactado.','Tell us what you need and how you would like us to contact you.')}</p><div className="quote-intro-checks"><span><Check/>{t('Sem compromisso de reparação','No repair commitment')}</span><span><Check/>{t('Uma resposta para o seu modelo e a sua avaria','An answer for your model and your fault')}</span><span><Check/>{t('Os seus dados tratados com cuidado','Your data handled with care')}</span></div><div className="quote-help"><MessageCircle size={22}/><p>{t('Prefere conversar?','Prefer to talk?')}<strong>{t('Ligue ou envie uma mensagem.','Call or send a message.')}</strong></p></div><ContactActions id="home-quote" quote={false}/></div><QuoteForm/></div></section>
  <section className="container hm-section"><Heading id="blog" title={t('Antes de reparar, leia isto','Read this before a repair')} to={localPath('/blog',lang)} link={t('Todos os artigos','All articles')}/><BlogGrid limit={3}/></section>
  <section className="container hm-section"><FAQs/></section>
 </div>;
}
