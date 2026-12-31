// Writes a ready-made HTML file for every public page, plus robots.txt, llms.txt and the sitemaps.
// Runs by itself after `yarn build`. Run `yarn prerender` to refresh the files after editing content
// in the admin panel. The backend must be running: REACT_APP_BACKEND_URL says where it is. It is read from
// the command line or from the same .env files as the build. To give it for one run:
//   REACT_APP_BACKEND_URL=https://glenntek.pt yarn prerender
// The same files, in the same order, that `craco build` reads: the first one that sets a value wins.
for(const name of ['.env.production.local','.env.local','.env.production','.env'])require('dotenv').config({path:require('path').join(__dirname,name)});
const fs=require('fs');const path=require('path');
const {inject}=require('./seo-middleware');
const build=path.join(__dirname,'build');
const template=path.join(__dirname,'.prerender-template.html');
const backend=process.env.PRERENDER_BACKEND_URL||process.env.REACT_APP_BACKEND_URL;
const GENERATED='<meta name="generator" content="glenntek-prerender">';
// build/index.html is also what the web server sends for unknown addresses and the admin panel,
// so on any other address the home page text is cleared before it is seen.
const GUARD='<script>if(location.pathname!=="/"){document.getElementById("root").innerHTML="";var c=document.querySelector("link[rel=canonical]");if(c)c.remove()}</script>';

const get=async url=>{const r=await fetch(backend+'/api/seo'+url,{signal:AbortSignal.timeout(20000)});if(!r.ok)throw new Error(url+' answered '+r.status);return r};
const write=(file,text)=>{
 const target=path.join(build,file);
 if(!target.startsWith(build+path.sep))throw new Error('Unexpected address '+file);
 fs.mkdirSync(path.dirname(target),{recursive:true});fs.writeFileSync(target+'.tmp',text);fs.renameSync(target+'.tmp',target);
};

(async()=>{
 if(!backend)throw new Error('REACT_APP_BACKEND_URL is not set');
 // A fresh build has a clean index.html; later runs reuse the copy saved from it.
 const current=fs.readFileSync(path.join(build,'index.html'),'utf8');
 if(!current.includes(GENERATED))fs.writeFileSync(template,current);
 const shell=fs.readFileSync(template,'utf8').replace('</head>',GENERATED+'</head>');
 const {paths}=await (await get('/paths')).json();
 const pages=[];
 for(let i=0;i<paths.length;i+=8)pages.push(...await Promise.all(paths.slice(i,i+8).map(async p=>[p,await (await get('/document?path='+encodeURIComponent(p))).json()])));
 const files=[];
 for(const name of ['robots.txt','llms.txt','sitemap.xml','sitemap-services.xml','sitemap-locations.xml','sitemap-service-locations.xml','sitemap-blog.xml'])files.push([name,await (await get('/'+name)).text()]);
 // Everything was fetched, so now it is safe to write.
 const kept=new Set();
 for(const [p,data] of pages){
  if(data.status!==200)continue;
  let html=inject(shell,data);
  if(p==='/')html=html.replace('</body>',GUARD+'</body>');
  const file=path.join(p,'index.html');kept.add(path.join(build,file));write(file,html);
 }
 for(const [name,text] of files)write(name,text);
 // Remove pages that are no longer published.
 const sweep=dir=>{for(const entry of fs.readdirSync(dir,{withFileTypes:true})){
  const full=path.join(dir,entry.name);
  if(entry.isDirectory()){if(!(dir===build&&['static','images','fonts'].includes(entry.name))){sweep(full);if(!fs.readdirSync(full).length)fs.rmdirSync(full)}}
  else if(entry.name==='index.html'&&!kept.has(full)&&fs.readFileSync(full,'utf8').includes(GENERATED))fs.rmSync(full);
 }};
 sweep(build);
 console.log(`Prerender: ${kept.size} pages, robots.txt, llms.txt and sitemaps written.`);
})().catch(error=>{
 console.warn('\nPRERENDER SKIPPED: '+error.message+'\nThe site works, but search engines get no page text, robots.txt or sitemap. Start the backend and run: yarn prerender\n');
 if(process.env.npm_lifecycle_event==='prerender')process.exitCode=1;
});
