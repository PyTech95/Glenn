import { NavLink } from './Go.jsx';
import { House, ShieldCheck, ShoppingBag, UserRound, Wrench } from 'lucide-react';
import { useApp } from '../lib/store.jsx';

export function TabBar() {
  const { t, cartCount } = useApp();
  const tabs = [
    { to: '/', icon: House, label: t('Início', 'Home'), end: true },
    { to: '/repair', icon: Wrench, label: t('Reparar', 'Repair') },
    { to: '/shop', icon: ShoppingBag, label: t('Loja', 'Shop'), badge: cartCount },
    { to: '/protection', icon: ShieldCheck, label: t('Proteção', 'Protection') },
    { to: '/account', icon: UserRound, label: t('Conta', 'Account') },
  ];
  return (
    <nav className="shrink-0 border-t border-line bg-white" style={{ paddingBottom: 'var(--bottom)' }} aria-label={t('Secções', 'Sections')}>
      <div className="flex" style={{ height: 'var(--tabbar)' }}>
        {tabs.map(({ to, icon: Icon, label, end, badge }) => (
          <NavLink key={to} to={to} end={end} data-testid={`tab-${to === '/' ? 'home' : to.slice(1)}`}
            className={({ isActive }) => `relative flex flex-1 flex-col items-center justify-center gap-0.5 text-xs ${isActive ? 'font-bold text-teal' : 'font-medium text-mute'}`}>
            {({ isActive }) => (
              <>
                <span className="relative">
                  <Icon size={23} strokeWidth={isActive ? 2.4 : 1.9} />
                  {badge > 0 && <span className="num absolute -right-2.5 -top-1.5 grid h-[18px] min-w-[18px] place-items-center rounded-full bg-alert px-1 text-[11px] font-bold text-white" data-testid="cart-badge">{badge}</span>}
                </span>
                <span>{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </div>
    </nav>
  );
}
