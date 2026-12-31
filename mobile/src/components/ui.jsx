// The app's small building blocks: page frame, bottom sheet, fields, rows, messages.
import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Check, ChevronLeft, ChevronRight, Eye, EyeOff, LoaderCircle, Minus, Plus, X } from 'lucide-react';
import { useApp } from '../lib/store.jsx';

export function Spinner({ size = 20, className = '' }) {
  return <LoaderCircle size={size} className={`animate-spin ${className}`} aria-hidden="true" />;
}

export function Loading({ label }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-16 text-mute" role="status">
      <Spinner size={26} />
      {label && <span className="text-sm">{label}</span>}
    </div>
  );
}

// A page: a bar with the title on top, the content scrolling under it, an optional button bar fixed at the bottom.
export function Screen({ title, back = true, onBack, action, footer, children, tone = 'paper', flush = false, tabbed = false }) {
  const navigate = useNavigate();
  const { t } = useApp();
  const goBack = onBack || (() => (window.history.length > 1 ? navigate(-1) : navigate('/')));
  return (
    <div className={`flex h-full flex-col ${tone === 'white' ? 'bg-white' : 'bg-paper'}`}>
      <header className="shrink-0 bg-inherit" style={{ paddingTop: 'var(--top)' }}>
        <div className="flex h-14 items-center gap-1 px-2">
          {back ? (
            <button type="button" onClick={goBack} aria-label={t('Voltar', 'Back')} data-testid="screen-back"
              className="grid h-11 w-11 place-items-center rounded-full active:bg-bench">
              <ChevronLeft size={24} />
            </button>
          ) : <span className="w-3" />}
          <h1 className="min-w-0 flex-1 truncate text-lg font-extrabold" data-testid="screen-title">{title}</h1>
          {action}
        </div>
      </header>
      <main className={`min-h-0 flex-1 overflow-y-auto ${flush ? '' : 'px-5 pb-8 pt-2'}`}>{children}</main>
      {footer && (
        <div className="shrink-0 border-t border-line bg-white px-5 pt-3" style={{ paddingBottom: tabbed ? '12px' : 'calc(12px + var(--bottom))' }}>{footer}</div>
      )}
    </div>
  );
}

// A panel that slides up from the bottom, for a choice or a short form.
export function Sheet({ open, onClose, title, children, footer }) {
  const { t } = useApp();
  const panel = useRef(null);
  useEffect(() => {
    if (!open) return undefined;
    const onKey = (event) => { if (event.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    panel.current?.focus();
    return () => document.removeEventListener('keydown', onKey);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center" role="dialog" aria-modal="true" aria-label={title}>
      <button type="button" className="absolute inset-0 animate-fade-in bg-ink/45" aria-label={t('Fechar', 'Close')} onClick={onClose} />
      <div ref={panel} tabIndex={-1} className="relative flex max-h-[92%] w-full max-w-xl animate-sheet-up flex-col rounded-t-block bg-white outline-none"
        style={{ paddingBottom: 'var(--bottom)' }}>
        <div className="flex shrink-0 items-center gap-2 px-5 pb-1 pt-4">
          <h2 className="min-w-0 flex-1 text-xl font-extrabold">{title}</h2>
          <button type="button" onClick={onClose} aria-label={t('Fechar', 'Close')} className="grid h-10 w-10 place-items-center rounded-full bg-bench" data-testid="sheet-close">
            <X size={20} />
          </button>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto px-5 pb-5 pt-2">{children}</div>
        {footer && <div className="shrink-0 border-t border-line px-5 py-3">{footer}</div>}
      </div>
    </div>
  );
}

export function Field({ label, hint, error, children }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {error ? <small className="!text-alert" role="alert">{error}</small> : hint ? <small>{hint}</small> : null}
    </label>
  );
}

export function PasswordField({ label, value, onChange, autoComplete, hint, testId }) {
  const { t } = useApp();
  const [shown, setShown] = useState(false);
  return (
    <Field label={label} hint={hint}>
      <span className="relative block">
        <input className="input !pr-12" type={shown ? 'text' : 'password'} value={value} maxLength={72} autoComplete={autoComplete} onChange={(e) => onChange(e.target.value)} data-testid={testId} />
        <button type="button" className="absolute right-1 top-1/2 grid h-11 w-11 -translate-y-1/2 place-items-center text-mute" onClick={() => setShown(!shown)}
          aria-label={shown ? t('Esconder palavra-passe', 'Hide password') : t('Mostrar palavra-passe', 'Show password')}>
          {shown ? <EyeOff size={20} /> : <Eye size={20} />}
        </button>
      </span>
    </Field>
  );
}

export function Check2({ checked, onChange, children, testId }) {
  return (
    <label className="flex cursor-pointer items-start gap-3 py-1">
      <input type="checkbox" className="peer sr-only" checked={checked} onChange={(event) => onChange(event.target.checked)} data-testid={testId} />
      <span className={`mt-0.5 grid h-6 w-6 shrink-0 place-items-center rounded-lg border-2 peer-focus-visible:outline peer-focus-visible:outline-2 peer-focus-visible:outline-teal ${checked ? 'border-teal bg-teal text-white' : 'border-line bg-white'}`}>
        {checked && <Check size={16} strokeWidth={3} />}
      </span>
      <span className="text-sm leading-snug text-ink">{children}</span>
    </label>
  );
}

export function Switch({ checked, onChange, label, testId }) {
  return (
    <button type="button" role="switch" aria-checked={checked} aria-label={label} onClick={() => onChange(!checked)} data-testid={testId}
      className={`relative h-8 w-14 shrink-0 rounded-full transition-colors ${checked ? 'bg-teal' : 'bg-line'}`}>
      <span className={`absolute top-1 h-6 w-6 rounded-full bg-white shadow transition-all ${checked ? 'left-7' : 'left-1'}`} />
    </button>
  );
}

export function Stepper({ value, min = 1, max = 10, onChange, label }) {
  return (
    <div className="inline-flex items-center rounded-2xl border border-line bg-white" role="group" aria-label={label}>
      <button type="button" className="grid h-11 w-11 place-items-center disabled:opacity-30" disabled={value <= min} onClick={() => onChange(value - 1)} aria-label="−" data-testid="qty-minus"><Minus size={18} /></button>
      <span className="num w-8 text-center text-base font-bold" aria-live="polite" data-testid="qty-value">{value}</span>
      <button type="button" className="grid h-11 w-11 place-items-center disabled:opacity-30" disabled={value >= max} onClick={() => onChange(value + 1)} aria-label="+" data-testid="qty-plus"><Plus size={18} /></button>
    </div>
  );
}

// A line in a list that leads somewhere.
export function Row({ icon: Icon, title, text, right, onClick, href, tone, testId }) {
  const inner = (
    <>
      {Icon && (
        <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl ${tone === 'alert' ? 'bg-alert-soft text-alert' : 'bg-teal-soft text-teal-deep'}`}><Icon size={20} /></span>
      )}
      <span className="min-w-0 flex-1 text-left">
        <span className={`block text-base font-semibold ${tone === 'alert' ? 'text-alert' : ''}`}>{title}</span>
        {text && <span className="block text-sm text-mute">{text}</span>}
      </span>
      {right === undefined ? <ChevronRight size={20} className="shrink-0 text-mute" /> : right}
    </>
  );
  const className = 'flex w-full items-center gap-3 py-3.5 active:opacity-70';
  if (href) return <a href={href} target={href.startsWith('http') ? '_blank' : undefined} rel="noopener noreferrer" className={className} data-testid={testId}>{inner}</a>;
  if (onClick) return <button type="button" onClick={onClick} className={className} data-testid={testId}>{inner}</button>;
  return <div className={className} data-testid={testId}>{inner}</div>;
}

export function Empty({ icon: Icon, title, text, children }) {
  return (
    <div className="flex flex-col items-center px-4 py-12 text-center">
      {Icon && <span className="mb-4 grid h-16 w-16 place-items-center rounded-full bg-bench text-teal"><Icon size={28} /></span>}
      <h2 className="text-xl font-extrabold">{title}</h2>
      {text && <p className="mt-2 max-w-xs text-mute">{text}</p>}
      {children && <div className="mt-6 w-full max-w-xs">{children}</div>}
    </div>
  );
}

export function Notice({ tone = 'info', icon: Icon, title, children, action }) {
  const tones = { info: 'bg-blue-soft text-ink', ok: 'bg-leaf-soft text-ink', warn: 'bg-amber-soft text-ink', alert: 'bg-alert-soft text-ink' };
  const iconTones = { info: 'text-blue', ok: 'text-leaf', warn: 'text-amber', alert: 'text-alert' };
  return (
    <div className={`flex gap-3 rounded-tile p-4 ${tones[tone]}`} role={tone === 'alert' ? 'alert' : undefined}>
      {Icon && <Icon size={20} className={`mt-0.5 shrink-0 ${iconTones[tone]}`} />}
      <div className="min-w-0 flex-1 text-sm leading-snug">
        {title && <p className="mb-0.5 text-base font-bold">{title}</p>}
        {children}
        {action && <div className="mt-3">{action}</div>}
      </div>
    </div>
  );
}

// Progress as a circuit trace. `steps` are labels; `current` is the index reached.
// `finished` is for the last step once nothing more will happen: its pad is filled like the others.
export function Trace({ steps, current, cancelled = false, finished = false }) {
  return (
    <div>
      <div className="trace" aria-hidden="true">
        {steps.map((step, index) => (
          <span key={step} className="contents">
            {index > 0 && <span className="trace-track" data-state={!cancelled && index <= current ? 'done' : ''} />}
            <span className="trace-pad" data-state={cancelled ? '' : index < current || (finished && index === current) ? 'done' : index === current ? 'now' : ''} />
          </span>
        ))}
      </div>
      <div className="relative mt-2 h-4 text-xs text-mute">
        {steps.map((step, index) => {
          const last = steps.length - 1;
          const named = steps.length <= 4 || (!cancelled && index === current) || (index === 0 && (cancelled || current > 1)) || (index === last && (cancelled || current < last - 1));
          if (!named) return null;
          const place = index === 0 ? 'left-0' : index === last ? 'right-0' : '-translate-x-1/2';
          return (
            <span key={step} style={index > 0 && index < last ? { left: `${(index / last) * 100}%` } : undefined}
              className={`absolute top-0 whitespace-nowrap ${place} ${!cancelled && index === current ? 'font-bold text-teal-deep' : ''}`}>{step}</span>
          );
        })}
      </div>
    </div>
  );
}

export function Toasts() {
  const { toasts } = useApp();
  if (!toasts.length) return null;
  return (
    <div className="pointer-events-none fixed inset-x-0 z-[60] flex flex-col items-center gap-2 px-4" style={{ top: 'calc(var(--top) + 10px)' }} aria-live="polite">
      {toasts.map((item) => (
        <div key={item.id} data-testid="toast" className={`pointer-events-auto max-w-sm animate-toast-in rounded-2xl px-4 py-3 text-sm font-semibold text-white shadow-lg ${item.kind === 'error' ? 'bg-alert' : 'bg-ink'}`}>
          {item.text}
        </div>
      ))}
    </div>
  );
}

export function SectionTitle({ children, action }) {
  return (
    <div className="mb-2 mt-7 flex items-end justify-between gap-3">
      <h2 className="text-xl font-extrabold">{children}</h2>
      {action}
    </div>
  );
}

export function Card({ children, className = '', ...rest }) {
  return <div className={`rounded-tile border border-line bg-white ${className}`} {...rest}>{children}</div>;
}
