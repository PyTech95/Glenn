import { useEffect, useRef, useState } from 'react';
import { HashRouter, MemoryRouter, Route, Routes, useLocation, useNavigate } from 'react-router-dom';
import { App as PhoneApp } from '@capacitor/app';
import { AppProvider, useApp } from './lib/store.jsx';
import { demoPlatform, isNative, onDemoPlatform, setDemoPlatform } from './lib/native.js';
import { backHeld } from './lib/guard.js';
import { TabBar } from './components/TabBar.jsx';
import { Toasts } from './components/ui.jsx';
import Home from './screens/Home.jsx';
import Repair from './screens/Repair.jsx';
import Repairs from './screens/Repairs.jsx';
import RepairDetail from './screens/RepairDetail.jsx';
import Shop from './screens/Shop.jsx';
import Product from './screens/Product.jsx';
import Cart from './screens/Cart.jsx';
import Checkout from './screens/Checkout.jsx';
import Orders from './screens/Orders.jsx';
import OrderDetail from './screens/OrderDetail.jsx';
import Protection from './screens/Protection.jsx';
import DeviceDetail from './screens/DeviceDetail.jsx';
import Stolen from './screens/Stolen.jsx';
import Alarm from './screens/Alarm.jsx';
import Account from './screens/Account.jsx';
import Auth from './screens/Auth.jsx';
import Profile from './screens/Profile.jsx';

const TABS = ['/', '/repair', '/shop', '/protection', '/account'];

function DemoBar() {
  const { lang, setLang } = useApp();
  const [phone, setPhone] = useState(demoPlatform());
  useEffect(() => onDemoPlatform(() => setPhone(demoPlatform())), []);
  const pill = (active) => `rounded-full px-2.5 py-1 text-xs font-bold ${active ? 'bg-white text-ink' : 'text-white/80'}`;
  return (
    <div className="flex shrink-0 items-center gap-2 bg-ink px-3 py-1.5 text-xs text-white" data-testid="demo-bar">
      <span className="mr-auto font-semibold">{lang === 'en' ? 'Demo, made-up data' : 'Demonstração, dados fictícios'}</span>
      <span className="flex rounded-full bg-white/15 p-0.5">
        <button type="button" className={pill(phone === 'android')} onClick={() => setDemoPlatform('android')} data-testid="demo-android">Android</button>
        <button type="button" className={pill(phone === 'ios')} onClick={() => setDemoPlatform('ios')} data-testid="demo-ios">iPhone</button>
      </span>
      <span className="flex rounded-full bg-white/15 p-0.5">
        <button type="button" className={pill(lang === 'pt')} onClick={() => setLang('pt')} data-testid="demo-pt">PT</button>
        <button type="button" className={pill(lang === 'en')} onClick={() => setLang('en')} data-testid="demo-en">EN</button>
      </span>
    </div>
  );
}

function Shell({ navigateRef }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { ready, online, t } = useApp();
  navigateRef.current = navigate;

  // The phone's own back button: back through the app, and out only from the first screen.
  useEffect(() => {
    if (!isNative()) return undefined;
    let handle;
    PhoneApp.addListener('backButton', () => {
      if (backHeld()) return;      // the armed movement alarm cannot be left with the back button
      const path = window.location.hash.replace(/^#/, '') || '/';
      if (path === '/') PhoneApp.exitApp();
      else if (TABS.includes(path)) navigate('/');
      else navigate(-1);
    }).then((h) => { handle = h; });
    return () => { if (handle) handle.remove(); };
  }, [navigate]);

  if (!ready) {
    return <div className="grid h-full place-items-center bg-paper" role="status" aria-label="Glenntek"><div className="h-9 w-9 animate-spin rounded-full border-[3px] border-line border-t-teal" /></div>;
  }
  const showTabs = TABS.includes(location.pathname);
  return (
    <div className="mx-auto flex h-full max-w-xl flex-col bg-paper">
      {__DEMO__ && <DemoBar />}
      {!online && (
        <div className="shrink-0 bg-amber px-4 py-2 text-center text-sm font-semibold text-white" role="status" style={__DEMO__ ? undefined : { paddingTop: 'calc(8px + var(--top))' }}>
          {t('Sem ligação à internet. Alguns dados podem estar desatualizados.', 'No internet connection. Some details may be out of date.')}
        </div>
      )}
      <div className="min-h-0 flex-1">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/repair" element={<Repair />} />
          <Route path="/repairs" element={<Repairs />} />
          <Route path="/repairs/:id" element={<RepairDetail />} />
          <Route path="/shop" element={<Shop />} />
          <Route path="/shop/p/:id" element={<Product />} />
          <Route path="/cart" element={<Cart />} />
          <Route path="/checkout" element={<Checkout />} />
          <Route path="/orders" element={<Orders />} />
          <Route path="/orders/:id" element={<OrderDetail />} />
          <Route path="/protection" element={<Protection />} />
          <Route path="/protection/device/:id" element={<DeviceDetail />} />
          <Route path="/protection/stolen" element={<Stolen />} />
          <Route path="/protection/alarm" element={<Alarm />} />
          <Route path="/account" element={<Account />} />
          <Route path="/account/:mode" element={<Auth />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </div>
      {showTabs && <TabBar />}
      <Toasts />
    </div>
  );
}

export default function App() {
  const navigateRef = useRef(null);
  // The preview runs inside a frame with no address bar of its own, so it keeps its place in memory.
  const Router = __DEMO__ ? MemoryRouter : HashRouter;
  return (
    <Router>
      <AppProvider navigateRef={navigateRef}>
        <Shell navigateRef={navigateRef} />
      </AppProvider>
    </Router>
  );
}
