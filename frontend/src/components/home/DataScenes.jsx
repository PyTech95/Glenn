import { useRef } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight,Image as Photo,MessageCircle,Music,FileText,X,ShieldCheck } from 'lucide-react';
import { useSite,useText,localPath } from '../../lib/context';
import { DeviceStack } from './DeviceStack';
import { useInView } from './useInView';

const Transfer=()=> <><DeviceStack device="android" sizes="300px" className="from"/><DeviceStack device="phoneReady" sizes="300px" className="to"/><span className="hm-files">{[Photo,MessageCircle,Music,FileText].map((Icon,i)=><i key={i} style={{'--i':i}}><Icon size={19}/></i>)}</span></>;
const Virus=()=>{const t=useText();return <><DeviceStack device="laptopReady" sizes="460px"/><span className="hm-popups">{[['Ganhou um prémio!','You won a prize!'],['O seu PC está em risco','Your PC is at risk'],['Ligue já para o apoio','Call support now']].map(([pt,en],i)=><i key={pt} style={{'--i':i}}>{t(pt,en)}<X size={14}/></i>)}</span><span className="hm-shield"><ShieldCheck size={34} strokeWidth={1.8}/></span></>};
const Recover=({seen})=> <><DeviceStack device="disk" step={seen?1:0} spread={.8} sizes="400px"/><span className="hm-found">{[Photo,FileText,Photo].map((Icon,i)=><i key={i} style={{'--i':i}}><Icon size={22}/></i>)}</span></>;

export const SCENES={'transferencia-de-dados':Transfer,'remocao-de-virus':Virus,'recuperacao-de-dados':Recover};
const ITEMS=[
 ['transferencia-de-dados',Transfer,'Transferência de dados','Data transfer','Passamos contactos, fotografias, mensagens e documentos do equipamento antigo para o novo.','We move contacts, photos, messages and documents from your old device to the new one.'],
 ['remocao-de-virus',Virus,'Remoção de vírus','Virus removal','Encontramos e removemos vírus, publicidade indesejada e programas que não instalou.','We find and remove viruses, unwanted adverts and programs you did not install.'],
 ['recuperacao-de-dados',Recover,'Recuperação de dados','Data recovery','Ficheiros apagados ou um disco que não abre? Pare de o usar e peça uma avaliação.','Deleted files or a drive that will not open? Stop using it and request an assessment.'],
];
const Card=({item})=>{const [slug,Scene,pt,en,desc,descEn]=item;const {pages,lang}=useSite();const t=useText();const ref=useRef(null);const seen=useInView(ref,{once:false,margin:'0px 0px -20% 0px'});const published=pages.some(p=>p.slug===slug);
 return <Link ref={ref} className={`hm-data ${slug} ${seen?'live':''}`} data-testid={`data-${slug}`} to={localPath(published?'/'+slug:'/orcamento',lang)} state={published?undefined:{context:{service:pt}}}><span className="hm-scene" aria-hidden="true"><Scene seen={seen}/></span><strong>{t(pt,en)}</strong><span className="hm-data-text">{t(desc,descEn)}</span><span className="hm-more">{published?t('Saber mais','Learn more'):t('Pedir orçamento','Get a quote')}<ArrowUpRight size={18}/></span></Link>};
export const DataScenes=()=> <div className="hm-data-grid" data-testid="data-services">{ITEMS.map(item=><Card key={item[0]} item={item}/>)}</div>;
