import os, json, re
from html import escape
from fastapi import APIRouter
from fastapi.responses import Response
from db import db
from richtext import to_html

router=APIRouter(prefix='/api/seo')
# slug: (title pt, title en, description pt, description en)
STATIC={
 '':('Reparação de telemóveis, tablets e PC em Alverca e Lisboa','Phone, tablet and laptop repair in Alverca and Lisbon','Reparação de iPhone, Android, portáteis, MacBook, tablets e computadores, recuperação de dados e remoção de vírus. Orçamento antes de reparar.','iPhone, Android, laptop, MacBook, tablet and computer repair, data recovery and virus removal. A quote before any repair.'),
 'reparacoes':('Serviços de reparação: telemóveis, tablets e PC','Repair services: phones, tablets and computers','Ecrã, bateria, carga, danos por água, vírus e recuperação de dados. Escolha o equipamento, descreva o problema e peça um orçamento.','Screen, battery, charging, water damage, viruses and data recovery. Choose your device, describe the problem and request a quote.'),
 'marcas':('Reparação por marca e modelo','Repair by brand and model','Consulte a disponibilidade de reparação para a marca e o modelo do seu telemóvel, tablet ou computador em Portugal.','Check repair availability for the brand and model of your phone, tablet or computer in Portugal.'),
 'localizacoes':('Reparação perto de si: confirme a sua zona','Repair near you: check your area','Pesquise por cidade ou código postal e confirme a cobertura e a forma de atendimento para reparar o seu equipamento.','Search by city or postcode and confirm coverage and service arrangements to repair your device.'),
 'como-funciona':('Como funciona a reparação, passo a passo','How repair works, step by step','Escolha o dispositivo, descreva o problema, receba a avaliação e o orçamento e decida. Nada avança sem a sua autorização.','Choose the device, describe the problem, get the assessment and quote, and decide. Nothing goes ahead without your approval.'),
 'sobre-nos':('Sobre a Glenntek','About Glenntek','A Glenntek ajuda a dar mais vida à sua tecnologia, com avaliação clara e uma decisão informada antes de substituir um equipamento.','Glenntek helps give your technology a longer life, with a clear assessment and an informed decision before you replace a device.'),
 'contactos':('Contactos','Contact us','Conte-nos o que aconteceu ao seu telemóvel, tablet ou computador e diga-nos como prefere ser contactado.','Tell us what happened to your phone, tablet or computer and how you prefer to be contacted.'),
 'blog':('Blog: conselhos sobre telemóveis, computadores e dados','Blog: advice on phones, computers and data','Guias práticos sobre ecrãs, baterias, vírus, cópias de segurança, recuperação de dados e direitos do consumidor em Portugal.','Practical guides on screens, batteries, viruses, backups, data recovery and consumer rights in Portugal.'),
 'faq':('Perguntas frequentes sobre reparação','Repair: frequently asked questions','Respostas sobre preços, avaliação, orçamento, cópias de segurança e atendimento na sua zona.','Answers about prices, assessments, quotes, backups and service in your area.'),
 'orcamento':('Peça o seu orçamento','Request a quote','Descreva o dispositivo, o problema e a localização. Pedido sem compromisso de reparação.','Describe the device, issue and location. No commitment to repair.'),
 'privacidade':('Política de Privacidade','Privacy Policy','Informação sobre os dados recolhidos, finalidades, conservação e direitos.','Information about collected data, purposes, retention and your rights.'),
 'cookies':('Política de Cookies','Cookie Policy','Cookies essenciais e preferências de análise e marketing.','Essential cookies and analytics and marketing preferences.'),
 'termos':('Termos e Condições','Terms and Conditions','Condições de utilização do website e dos pedidos de orçamento.','Terms for website use and repair enquiries.')}
NOINDEX_STATIC={'orcamento','privacidade','cookies','termos'}
# These describe a brand, place or person, so they stay out of search until someone confirms the facts.
NEEDS_CHECK={'brand','model','district','municipality','location','service_area','service_location','review'}
SITEMAPS={'services':['service','repair','brand','model','device','campaign'],'locations':['location','service_area','district','municipality'],'service-locations':['service_location'],'blog':['blog']}
MONTHS=['janeiro','fevereiro','março','abril','maio','junho','julho','agosto','setembro','outubro','novembro','dezembro']
MONTHS_EN=['January','February','March','April','May','June','July','August','September','October','November','December']

def translated(page,key,en):
    return page.get(key+'_en') or page.get(key,'') if en else page.get(key,'')

def base_url():
    return os.environ['SITE_URL'].rstrip('/')

def indexable(page):
    return page.get('status')=='published' and not page.get('noindex',True) and (bool(page.get('verified')) or page.get('kind') not in NEEDS_CHECK)

def reached_directly(pages):
    """Leaves out places and local services that are listed on the page of their municipality."""
    hubs={p.get('municipality') for p in pages if p['kind']=='municipality'}
    return [p for p in pages if p['kind'] not in ('service_area','service_location') or p.get('municipality') not in hubs]

def local_business(page,base,canonical):
    address={'@type':'PostalAddress','streetAddress':page['address'],'addressLocality':page.get('municipality',''),'addressCountry':'PT'}
    parts=re.match(r'^(.+?),\s*(\d{4}-\d{3})\s+(.+)$',page['address'])
    if parts:address.update(streetAddress=parts[1],postalCode=parts[2],addressLocality=parts[3])
    data={'@type':'LocalBusiness','@id':canonical+'#shop','name':'Glenntek '+(page.get('place') or page.get('municipality','')).split(' ')[0],'address':address,'telephone':page.get('phone',''),'url':canonical,'image':base+'/images/og-glenntek.jpg','parentOrganization':{'@id':base+'/#organization'}}
    if page.get('lat'):data['geo']={'@type':'GeoCoordinates','latitude':page['lat'],'longitude':page['lon']}
    if page.get('maps_url'):data['hasMap']=page['maps_url']
    if page.get('opening_hours'):data['openingHours']=page['opening_hours'].split(', ')
    return data

def long_date(value,en):
    year,month,day=value[:10].split('-')
    return f'{int(day)} {MONTHS_EN[int(month)-1]} {year}' if en else f'{int(day)} de {MONTHS[int(month)-1]} de {year}'

def organization(base,settings):
    org={'@type':'Organization','@id':base+'/#organization','name':settings['business_name'],'url':base+'/','logo':{'@type':'ImageObject','url':base+'/images/logo-glenntek.png','width':512,'height':512},'image':base+'/images/og-glenntek.jpg','areaServed':{'@type':'Country','name':'Portugal'}}
    if settings.get('phone'):org['telephone']=settings['phone']
    if settings.get('email'):org['email']=settings['email']
    # A street address is published only after the owner confirms the business details.
    if settings.get('verified_business') and settings.get('address'):
        org['@type']=['Organization','LocalBusiness'];org['address']=settings['address']
    return org

async def document_data(path):
    clean=path.split('?')[0].strip('/')
    en=clean=='en' or clean.startswith('en/')
    slug=clean[3:] if clean.startswith('en/') else '' if clean=='en' else clean
    settings=await db.settings.find_one({'id':'business'},{'_id':0})
    base=base_url()
    canonical=base+('/en' if en else '')+('/'+slug+'/' if slug else '/')
    page=None;status=200;content='';faqs=[];kind='website'
    shop=await db.pages.find_one({'kind':'location','physical':True,'verified':True,'status':'published'},{'_id':0})
    if slug in STATIC:
        pt,eng,desc,desc_en=STATIC[slug];title=eng if en else pt;description=desc_en if en else desc
        override=settings.get('static_seo',{}).get(slug or 'home',{})
        title=override.get('title_en' if en else 'title') or title
        description=override.get('description_en' if en else 'description') or description
        noindex=slug in NOINDEX_STATIC
        if slug in ('','faq'):
            from seed import FAQ
            own=await db.pages.find({'kind':'faq','status':'published'},{'_id':0,'faqs':1}).to_list(100)
            faqs=[f for p in own for f in p.get('faqs',[]) if f.get('q') and f.get('a')] or FAQ
    elif slug.startswith('admin'):
        title='Administração Glenntek';description='Área reservada';noindex=True
    else:
        page=await db.pages.find_one({'slug':slug,'status':'published'},{'_id':0})
        if not page:
            status=404;title='Page not found' if en else 'Página não encontrada';description='';noindex=True
        else:
            title=translated(page,'seo_title',en) or translated(page,'title',en)
            description=translated(page,'seo_description',en) or translated(page,'intro',en)
            content=translated(page,'content',en);faqs=page.get('faqs',[]);kind=page['kind']
            noindex=not indexable(page) or (en and not page.get('content_en'))
    heading=translated(page,'title',en) if page else title.replace(' | Glenntek','')
    title=title if 'Glenntek' in title else title+' | Glenntek'
    image=base+(page['image'] if page and page.get('image','').startswith('/images/') and page['image'].endswith('.jpg') else '/images/og-glenntek.jpg')
    org=organization(base,settings)
    if shop and shop.get('address'):
        org['location']={'@id':f'{base}/{shop["slug"]}/#shop'}
        org.setdefault('telephone',shop.get('phone',''))
    graph=[org,{'@type':'WebSite','@id':base+'/#website','name':'Glenntek','url':base+'/','inLanguage':['pt-PT','en'],'publisher':{'@id':base+'/#organization'}}]
    home={'@type':'ListItem','position':1,'name':'Home' if en else 'Início','item':base+('/en/' if en else '/')}
    if status==200 and slug and slug in STATIC:
        graph.append({'@type':'BreadcrumbList','itemListElement':[home,{'@type':'ListItem','position':2,'name':heading,'item':canonical}]})
    if shop and shop.get('address') and slug in ('','contactos','localizacoes','sobre-nos'):graph.append(local_business(shop,base,f'{base}/{shop["slug"]}/'))
    if page:
        section='blog' if kind=='blog' else 'reparacoes' if kind in ('service','repair') else ''
        trail=[home]
        if kind in ('location','service_area','municipality','service_location'):
            prefix=base+('/en' if en else '')
            trail.append({'@type':'ListItem','position':2,'name':'Locations' if en else 'Localizações','item':prefix+'/localizacoes/'})
            hub=None if kind=='municipality' else await db.pages.find_one({'kind':'municipality','municipality':page.get('municipality'),'status':'published'},{'_id':0,'slug':1})
            if hub:trail.append({'@type':'ListItem','position':3,'name':page['municipality'],'item':f'{prefix}/{hub["slug"]}/'})
        if section:trail.append({'@type':'ListItem','position':2,'name':'Blog' if section=='blog' else 'Repairs' if en else 'Reparações','item':f'{base}{"/en" if en else ""}/{section}/'})
        trail.append({'@type':'ListItem','position':len(trail)+1,'name':heading,'item':canonical})
        graph.append({'@type':'BreadcrumbList','itemListElement':trail})
        if kind=='blog':
            graph.append({'@type':'BlogPosting','@id':canonical+'#article','headline':heading,'description':description,'image':image,'datePublished':page['created_at'],'dateModified':page['updated_at'],'author':{'@id':base+'/#organization'},'publisher':{'@id':base+'/#organization'},'mainEntityOfPage':canonical,'articleSection':page.get('category',''),'inLanguage':'en' if en else 'pt-PT'})
        elif kind in ('service_area','municipality') and not noindex:
            area={'@type':'Place','name':page.get('place') or page.get('municipality','')}
            if page.get('lat'):area['geo']={'@type':'GeoCoordinates','latitude':page['lat'],'longitude':page['lon']}
            graph.append({'@type':'Service','@id':canonical+'#service','name':heading,'serviceType':'Phone and computer repair' if en else 'Reparação de telemóveis e computadores','description':description,'provider':{'@id':base+'/#organization'},'areaServed':area,'url':canonical})
        elif kind in ['service','repair','service_location'] and not noindex:
            graph.append({'@type':'Service','@id':canonical+'#service','name':heading,'serviceType':heading,'description':description,'provider':{'@id':base+'/#organization'},'areaServed':page.get('municipality') or {'@type':'Country','name':'Portugal'},'url':canonical})
        if kind=='location' and page.get('physical') and page.get('verified') and page.get('address'):
            graph.append(local_business(page,base,canonical))
    if faqs and not noindex:
        graph.append({'@type':'FAQPage','mainEntity':[{'@type':'Question','name':f.get('q_en') or f['q'] if en else f['q'],'acceptedAnswer':{'@type':'Answer','text':f.get('a_en') or f['a'] if en else f['a']}} for f in faqs if f.get('q') and f.get('a')]})
    meta={'title':title,'description':description[:350],'canonical':canonical,'robots':'noindex, follow' if noindex else 'index, follow, max-image-preview:large, max-snippet:-1','lang':'en' if en else 'pt-PT','image':image,'type':'article' if kind=='blog' else 'website','graph':{'@context':'https://schema.org','@graph':graph},'alternates':[]}
    if status==200 and not slug.startswith('admin') and (not page or (page.get('title_en') and page.get('content_en'))):
        for code,prefix in [('pt-PT',''),('en','/en'),('x-default','')]:meta['alternates'].append({'lang':code,'href':base+prefix+('/'+slug+'/' if slug else '/')})
    head=f'<title>{escape(title)}</title><meta name="description" content="{escape(meta["description"])}"><meta name="robots" content="{meta["robots"]}"><link rel="canonical" href="{escape(canonical)}">'
    for prop,value in [('og:site_name','Glenntek'),('og:title',title),('og:description',description[:350]),('og:url',canonical),('og:image',image),('og:image:width','1200'),('og:image:height','630'),('og:type',meta['type']),('og:locale','en_GB' if en else 'pt_PT')]:head+=f'<meta property="{prop}" content="{escape(value)}">'
    if kind=='blog' and page:head+=f'<meta property="article:published_time" content="{escape(page["created_at"])}"><meta property="article:modified_time" content="{escape(page["updated_at"])}">'
    for name,value in [('twitter:card','summary_large_image'),('twitter:title',title),('twitter:description',description[:350]),('twitter:image',image)]:head+=f'<meta name="{name}" content="{escape(value)}">'
    for alt in meta['alternates']:head+=f'<link rel="alternate" hreflang="{alt["lang"]}" href="{escape(alt["href"])}">'
    if settings.get('search_console'):head+=f'<meta name="google-site-verification" content="{escape(settings["search_console"])}">'
    if settings.get('bing_verification'):head+=f'<meta name="msvalidate.01" content="{escape(settings["bing_verification"])}">'
    head+='<script type="application/ld+json" id="gt-schema">'+json.dumps(meta['graph'],ensure_ascii=False).replace('<','\\u003c')+'</script>'
    return {'meta':meta,'head':head,'body':await body_html(slug,page,en,heading,description,content,faqs,kind,shop),'status':status}

async def body_html(slug,page,en,heading,description,content,faqs,kind,shop=None):
    """Plain, readable version of the page for visitors and crawlers that do not run JavaScript."""
    prefix='/en' if en else ''
    nav=[('reparacoes','Reparações','Repairs'),('marcas','Marcas','Brands'),('localizacoes','Localizações','Locations'),('como-funciona','Como funciona','How it works'),('sobre-nos','Sobre nós','About us'),('blog','Blog','Blog'),('faq','Perguntas frequentes','FAQ'),('contactos','Contactos','Contact')]
    body=f'<div class="ssr container"><header><a href="{prefix}/"><strong>Glenntek</strong></a><nav>'+''.join(f'<a href="{prefix}/{path}/">{eng if en else pt}</a> ' for path,pt,eng in nav)+f'</nav></header><main><h1>{escape(heading)}</h1>'
    if kind=='blog' and page:body+=f'<p><time datetime="{escape(page["created_at"][:10])}">{long_date(page["created_at"],en)}</time></p>'
    lead=translated(page,'intro',en) if page else description
    if lead:body+=f'<p>{escape(lead)}</p>'
    body+=to_html(content,prefix)
    if page and page.get('coverage'):body+='<h2>'+('Service area' if en else 'Área de atendimento')+'</h2><p>'+escape(translated(page,'coverage',en))+'</p><p>'+escape(translated(page,'service_method',en))+'</p>'
    if page and page.get('physical') and page.get('address'):body+=f'<address>{escape(page["address"])}<br>{escape(page.get("phone",""))}<br>{escape(translated(page,"hours",en))}</address>'
    if shop and shop.get('address') and slug in ('','contactos','localizacoes','sobre-nos'):
        body+=f'<section><h2>{"Our shop" if en else "A nossa loja"}</h2><p><a href="{prefix}/{escape(shop["slug"])}/">Glenntek {escape(shop.get("place") or shop.get("municipality",""))}</a></p><address>{escape(shop["address"])}<br>{escape(shop.get("phone",""))}<br>{escape(translated(shop,"hours",en))}</address></section>'
    if faqs:
        body+='<section><h2>'+('Frequently asked questions' if en else 'Perguntas frequentes')+'</h2>'
        for f in faqs:body+=f'<h3>{escape((f.get("q_en") or f.get("q","")) if en else f.get("q",""))}</h3><p>{escape((f.get("a_en") or f.get("a","")) if en else f.get("a",""))}</p>'
        body+='</section>'
    groups=[]
    fields={'_id':0,'slug':1,'title':1,'title_en':1,'intro':1,'intro_en':1,'kind':1,'created_at':1,'municipality':1}
    kinds={'':['service','repair','blog'],'reparacoes':['service','repair'],'blog':['blog'],'marcas':['brand'],'localizacoes':['location','service_area','municipality']}.get(slug)
    if kinds is None and page:kinds=['service','blog']
    if kinds:
        entries=await db.pages.find({'status':'published','kind':{'$in':kinds}},fields).sort('created_at',-1).to_list(2000)
        entries=[e for e in reached_directly(entries) if e['slug']!=slug]
        full=not page
        for label,label_en,wanted,limit in [('Serviços','Services',('service','repair'),50),('Artigos','Articles',('blog',),200 if slug=='blog' else 6),('Marcas e localizações','Brands and locations',('brand','location','service_area','municipality'),500)]:
            rows=[e for e in entries if e['kind'] in wanted][:limit]
            if rows:groups.append((label_en if en else label,rows,full))
    for label,rows,full in groups:
        body+=f'<section><h2>{label}</h2><ul>'
        for e in rows:body+=f'<li><a href="{prefix}/{escape(e["slug"])}/">{escape(translated(e,"title",en))}</a>'+(f'<br>{escape(translated(e,"intro",en))}' if full and translated(e,'intro',en) else '')+'</li>'
        body+='</ul></section>'
    return body+f'<p><a href="{prefix}/orcamento/">'+('Request a quote' if en else 'Pedir orçamento')+'</a></p></main></div>'

@router.get('/document')
async def document(path:str='/'):
    return await document_data(path[:500])

@router.get('/paths')
async def paths():
    """Public page addresses, used to write a ready-made HTML file for each one at build time."""
    pages=await db.pages.find({'status':'published','kind':{'$nin':['campaign','faq','review']}},{'_id':0,'slug':1,'content_en':1,'title_en':1}).to_list(5000)
    # Advertising pages stay out, except the ones meant for search engines too.
    pages+=await db.pages.find({'status':'published','kind':'campaign','noindex':False},{'_id':0,'slug':1,'content_en':1,'title_en':1}).to_list(100)
    result=[prefix+('/'+slug+'/' if slug else '/') for slug in STATIC for prefix in ('','/en')]
    for page in pages:
        result.append('/'+page['slug']+'/')
        if page.get('title_en') and page.get('content_en'):result.append('/en/'+page['slug']+'/')
    return {'paths':result}

@router.get('/robots.txt')
async def robots():
    # Search engines run the page's JavaScript, so the public data addresses must stay open to them.
    return Response('User-agent: *\nAllow: /\nAllow: /api/site\nAllow: /api/pages/\nAllow: /api/seo/\nDisallow: /api/\nDisallow: /admin\n\nSitemap: '+base_url()+'/sitemap.xml\n',media_type='text/plain')

async def public_entries(kinds):
    entries=await db.pages.find({'kind':{'$in':kinds},'status':'published','noindex':False},{'_id':0}).sort('created_at',1).to_list(50000)
    return [e for e in entries if indexable(e)]

@router.get('/llms.txt')
async def llms():
    """Short plain-text summary of the site for AI assistants (llmstxt.org format)."""
    base=base_url();settings=await db.settings.find_one({'id':'business'},{'_id':0})
    lines=['# Glenntek','','> '+STATIC[''][2],'','Glenntek is a device repair service for customers in Portugal. The site is in European Portuguese, with English versions under /en/. Prices are quoted individually after assessment, and no repair starts without the customer\'s approval.','']
    contact=[f'{label}: {settings[key]}' for key,label in [('phone','Phone'),('whatsapp','WhatsApp'),('email','Email'),('business_hours','Hours')] if settings.get(key)]
    if settings.get('verified_business') and settings.get('address'):contact.append('Address: '+settings['address'])
    shop=await db.pages.find_one({'kind':'location','physical':True,'verified':True,'status':'published'},{'_id':0})
    if shop and shop.get('address'):
        contact+=[f'Shop: [Glenntek {shop.get("place") or shop.get("municipality","")}]({base}/{shop["slug"]}/)','Shop address: '+shop['address'],'Shop phone: '+shop.get('phone',''),'Shop hours: '+(shop.get('hours_en') or shop.get('hours',''))]
    if contact:lines+=['## Contact','']+['- '+c for c in contact]+['']
    for label,kinds in [('Services',['service','repair','campaign']),('Guides',['blog']),('Areas served (customers bring devices to the Alverca shop)' if shop else 'Locations',['location','service_area','municipality','service_location'])]:
        entries=reached_directly(await public_entries(kinds))
        if entries:lines+=['## '+label,'']+[f'- [{e["title"]}]({base}/{e["slug"]}/): {e.get("seo_description") or e.get("intro","")}' for e in entries]+['']
    lines+=['## About','']+[f'- [{STATIC[s][0]}]({base}/{s}/): {STATIC[s][2]}' for s in ('como-funciona','sobre-nos','faq','contactos')]
    return Response('\n'.join(lines)+'\n',media_type='text/plain; charset=utf-8')

@router.get('/{filename}')
async def sitemap(filename:str):
    base=base_url()
    if filename=='sitemap.xml':
        names=[name for name,kinds in SITEMAPS.items() if name=='services' or await public_entries(kinds)]
        xml='<?xml version="1.0" encoding="UTF-8"?><sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<sitemap><loc>{escape(base)}/sitemap-{name}.xml</loc></sitemap>' for name in names)+'</sitemapindex>'
        return Response(xml,media_type='application/xml')
    name=filename.removeprefix('sitemap-').removesuffix('.xml')
    if name not in SITEMAPS:return Response('Not found',status_code=404)
    urls=[]
    if name=='services':
        for path in STATIC:
            if path not in NOINDEX_STATIC:
                for prefix in ['','/en']:urls.append((base+prefix+('/'+path+'/' if path else '/'),''))
    for entry in await public_entries(SITEMAPS[name]):
        urls.append((base+'/'+entry['slug']+'/',entry.get('updated_at','')))
        if entry.get('title_en') and entry.get('content_en'):urls.append((base+'/en/'+entry['slug']+'/',entry.get('updated_at','')))
    xml='<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+escape(url)+'</loc>'+('<lastmod>'+escape(date[:10])+'</lastmod>' if date else '')+'</url>' for url,date in urls)+'</urlset>'
    return Response(xml,media_type='application/xml')
