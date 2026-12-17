import { api } from './api';
// Loads the data for the first page before React takes over, so visitors and search
// engines keep seeing the ready-made page instead of a loading spinner.
export const preload={site:null,page:null,StaticPages:null,ContentPage:null};
const STATIC=['','reparacoes','marcas','localizacoes','como-funciona','sobre-nos','blog','faq','contactos','orcamento','privacidade','cookies','termos'];
export const preloadRoute=async()=>{
 const path=window.location.pathname;if(path.startsWith('/admin'))return;
 const slug=path.replace(/^\/en(?=\/|$)/,'').replace(/^\/+|\/+$/g,'');
 const jobs=[api.get('/site',{timeout:8000}).then(r=>{preload.site=r.data})];
 if(slug&&STATIC.includes(slug))jobs.push(import('../pages/StaticPages').then(m=>{preload.StaticPages=m.default}));
 if(!STATIC.includes(slug)){jobs.push(import('../pages/ContentPage').then(m=>{preload.ContentPage=m.default}));jobs.push(api.get('/pages/'+slug,{timeout:8000}).then(r=>{preload.page=r.data}))}
 await Promise.allSettled(jobs);
};
