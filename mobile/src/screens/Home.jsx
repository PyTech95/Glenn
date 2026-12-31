import { useEffect, useState } from 'react';
import { Link } from '../components/Go.jsx';
import { Clock, MapPin, MessageCircle, Navigation, Phone, ShieldCheck, ShoppingBag } from 'lucide-react';
import { Api, SITE } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { digits, openNow } from '../lib/format.js';
import { REPAIR_OPEN } from '../lib/options.js';
import { phoneProtected, phoneStatus } from '../lib/native.js';
import { PhoneLayers } from '../components/art.jsx';
import { OrderTicket, RepairTicket } from '../components/Ticket.jsx';
import { Card, Row, SectionTitle } from '../components/ui.jsx';
import logo from '../assets/logo-line.webp';

const OPEN_ORDER = ['new', 'confirmed', 'ready', 'shipped'];

function StoreCard() {
  const { config, t, lang } = useApp();
  const { store } = config;
  const state = openNow(store.opening_hours);
  const phone = store.phone ? `tel:${store.phone.replace(/\s/g, '')}` : null;
  const whatsapp = store.whatsapp
    ? `https://wa.me/${digits(store.whatsapp)}?text=${encodeURIComponent(t('Olá Glenntek, escrevo a partir da app.', 'Hello Glenntek, I am writing from the app.'))}` : null;
  return (
    <Card className="p-4" data-testid="store-card">
      {state && (
        <p className={`mb-2 flex items-center gap-2 text-sm font-bold ${state.open ? 'text-leaf' : 'text-mute'}`} data-testid="store-open">
          <span className={`h-2.5 w-2.5 rounded-full ${state.open ? 'bg-leaf' : 'bg-line'}`} />
          {state.open ? t(`Aberta agora, fecha às ${state.until}`, `Open now, closes at ${state.until}`) : t('Fechada agora', 'Closed now')}
        </p>
      )}
      <p className="flex gap-2.5 text-base"><MapPin size={19} className="mt-0.5 shrink-0 text-teal" /><span>{store.address}</span></p>
      <p className="mt-1.5 flex gap-2.5 text-base text-mute"><Clock size={19} className="mt-0.5 shrink-0 text-teal" /><span>{lang === 'en' ? (store.hours_en || store.hours) : store.hours}</span></p>
      <div className="mt-4 flex gap-2">
        {phone && <a href={phone} className="btn btn-primary btn-small flex-1" data-testid="store-call"><Phone size={17} />{t('Ligar', 'Call')}</a>}
        {whatsapp && <a href={whatsapp} target="_blank" rel="noopener noreferrer" className="btn btn-soft btn-small flex-1" data-testid="store-whatsapp"><MessageCircle size={17} />WhatsApp</a>}
        {store.maps_url && <a href={store.maps_url} target="_blank" rel="noopener noreferrer" className="btn btn-quiet btn-small flex-1" data-testid="store-map"><Navigation size={17} />{t('Como chegar', 'Directions')}</a>}
      </div>
    </Card>
  );
}

export default function Home() {
  const { t, lang, setLang, user } = useApp();
  const [repairs, setRepairs] = useState([]);
  const [orders, setOrders] = useState([]);
  const [protectedPhone, setProtectedPhone] = useState(false);
  const [tips, setTips] = useState([]);

  useEffect(() => {
    let alive = true;
    if (user) {
      Api.repairs().then((r) => alive && setRepairs(r.items.filter((x) => REPAIR_OPEN.includes(x.status)).slice(0, 2))).catch(() => {});
      Api.orders().then((r) => alive && setOrders(r.items.filter((x) => OPEN_ORDER.includes(x.status)).slice(0, 2))).catch(() => {});
    } else { setRepairs([]); setOrders([]); }
    phoneStatus().then((status) => alive && setProtectedPhone(phoneProtected(status)));
    return () => { alive = false; };
  }, [user]);

  // The newest advice articles of the website. They open on glenntek.pt.
  useEffect(() => {
    let alive = true;
    Api.site().then((site) => {
      if (!alive) return;
      const articles = (site.pages || []).filter((p) => p.kind === 'blog').sort((a, b) => String(b.created_at || '').localeCompare(String(a.created_at || '')));
      setTips(articles.slice(0, 3));
    }).catch(() => {});
    return () => { alive = false; };
  }, []);

  const firstName = user ? user.name.trim().split(/\s+/)[0] : '';
  const myModel = user && user.my_model;

  return (
    <div className="h-full overflow-y-auto" data-testid="home-screen">
      <header className="flex items-center justify-between px-5 pb-1" style={{ paddingTop: 'calc(var(--top) + 14px)' }}>
        <img src={logo} alt="Glenntek" className="h-9 w-auto" />
        {!__DEMO__ && (
          <button type="button" onClick={() => setLang(lang === 'en' ? 'pt' : 'en')} className="rounded-full border border-line bg-white px-3 py-1.5 text-sm font-bold" data-testid="lang-switch"
            aria-label={lang === 'en' ? 'Mudar para português' : 'Switch to English'}>
            {lang === 'en' ? 'PT' : 'EN'}
          </button>
        )}
      </header>

      <div className="px-5 pb-10">
        <h1 className="mt-5 text-3xl font-extrabold leading-tight" data-testid="home-greeting">
          {firstName ? t(`Olá, ${firstName}.`, `Hello, ${firstName}.`) : t('Uma nova vida para a sua tecnologia.', 'A new life for your technology.')}
        </h1>
        <p className="mt-1 text-lg text-mute">{t('O que precisa hoje?', 'What do you need today?')}</p>

        <Link to="/repair" className="relative mt-5 block overflow-hidden rounded-block bg-teal text-white active:bg-teal-deep" data-testid="home-repair">
          <div className="relative z-10 max-w-[62%] px-5 pb-5 pt-6">
            <h2 className="text-2xl font-extrabold leading-tight">{t('Reparar um equipamento', 'Repair a device')}</h2>
            <p className="mt-2 text-sm leading-snug text-white/85">{t('Diga-nos o que aconteceu. O orçamento vem sempre antes da reparação.', 'Tell us what happened. The quote always comes before the repair.')}</p>
            <span className="mt-4 inline-flex min-h-[42px] items-center rounded-xl bg-white px-4 text-sm font-bold text-teal-deep">{t('Pedir orçamento', 'Request a quote')}</span>
          </div>
          <div className="absolute -right-[14%] top-1/2 w-[62%] -translate-y-1/2"><PhoneLayers open broken /></div>
        </Link>

        <div className="mt-3 grid grid-cols-2 gap-3">
          <Link to="/shop" className="rounded-tile border border-line bg-white p-4 active:bg-bench" data-testid="home-shop">
            <span className="grid h-11 w-11 place-items-center rounded-xl bg-blue-soft text-blue"><ShoppingBag size={22} /></span>
            <h2 className="mt-3 text-lg font-extrabold leading-tight">{t('Capas e películas', 'Cases and screen protectors')}</h2>
            <p className="mt-1 text-sm text-mute">{myModel ? t(`Para o seu ${myModel}`, `For your ${myModel}`) : t('Levante e pague na loja', 'Collect and pay in the shop')}</p>
          </Link>
          <Link to="/protection" className="rounded-tile border border-line bg-white p-4 active:bg-bench" data-testid="home-protection">
            <span className={`grid h-11 w-11 place-items-center rounded-xl ${protectedPhone ? 'bg-leaf-soft text-leaf' : 'bg-teal-soft text-teal-deep'}`}><ShieldCheck size={22} /></span>
            <h2 className="mt-3 text-lg font-extrabold leading-tight">{t('Proteção contra roubo', 'Theft protection')}</h2>
            <p className={`mt-1 text-sm ${protectedPhone ? 'font-semibold text-leaf' : 'text-mute'}`}>
              {protectedPhone ? t('Este telemóvel está protegido', 'This phone is protected') : t('Saiba onde está o seu telemóvel', 'Know where your phone is')}
            </p>
          </Link>
        </div>

        {(repairs.length > 0 || orders.length > 0) && (
          <>
            <SectionTitle>{t('Os seus talões', 'Your tickets')}</SectionTitle>
            <div className="space-y-3">
              {repairs.map((repair) => <RepairTicket key={repair.id} repair={repair} to={`/repairs/${repair.id}`} />)}
              {orders.map((order) => <OrderTicket key={order.id} order={order} to={`/orders/${order.id}`} />)}
            </div>
          </>
        )}

        <SectionTitle>{t('Loja de Alverca', 'Alverca shop')}</SectionTitle>
        <StoreCard />

        {tips.length > 0 && (
          <>
            <SectionTitle>{t('Conselhos da Glenntek', 'Advice from Glenntek')}</SectionTitle>
            <Card className="divide-y divide-line px-4">
              {tips.map((tip) => (
                <Row key={tip.slug} title={lang === 'en' ? (tip.title_en || tip.title) : tip.title} href={`${SITE}${lang === 'en' ? '/en' : ''}/${tip.slug}/`} testId="home-tip" />
              ))}
            </Card>
          </>
        )}
      </div>
    </div>
  );
}
