import { createContext, useContext } from 'react';
export const SiteContext=createContext({settings:{},pages:[],districts:[],lang:'pt'});
export const useSite=()=>useContext(SiteContext);
export const useText=()=>{const {lang}=useSite();return (pt,en)=>lang==='en'?en:pt;};
// Page addresses end in '/', the same form as the canonical address and the sitemap.
export const localPath=(path,lang)=>{const [,page,rest]=path.match(/^([^?#]*)(.*)$/);return `${lang==='en'?'/en':''}${page.endsWith('/')?page:page+'/'}${rest}`};
export const pageText=(page,key,lang)=>lang==='en'?(page[key+'_en']||page[key]):page[key];
const CATEGORIES={Conselhos:'Tips',Dados:'Data',Segurança:'Security',Computador:'Computer',Portátil:'Laptop',Direitos:'Your rights'};
export const categoryText=(category,lang)=>lang==='en'?(CATEGORIES[category]||category):category;
export const pageDate=(page,lang)=>page.created_at?new Date(page.created_at).toLocaleDateString(lang==='en'?'en-GB':'pt-PT',{day:'numeric',month:'long',year:'numeric',timeZone:'UTC'}):'';
export const newestArticles=pages=>pages.filter(p=>p.kind==='blog').sort((a,b)=>(b.created_at||'').localeCompare(a.created_at||''));
