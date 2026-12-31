// One repair, followed step by step: where it is, when each step happened, what comes next,
// and a direct line to the shop about this very request.
import { useCallback, useEffect, useState } from 'react';
import { Navigate, useParams } from 'react-router-dom';
import { Check, MapPin, MessageCircle, Phone, RefreshCw } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { dateOnly, dateTime, digits } from '../lib/format.js';
import { REPAIR_STEPS, deviceByValue, issueByValue, repairNextText, repairStepLabels } from '../lib/options.js';
import { RepairTicket } from '../components/Ticket.jsx';
import { Card, Loading, Notice, Screen, SectionTitle } from '../components/ui.jsx';

// The steps as a list from top to bottom, each with the moment it was reached (when the shop recorded one).
function Timeline({ repair }) {
  const { t, lang } = useApp();
  const labels = repairStepLabels(t);
  const closed = repair.status === 'lost';
  const reached = {};
  (repair.history || []).forEach((step) => { reached[step.status] = step.at; });      // the latest time each step was set
  const current = REPAIR_STEPS.indexOf(repair.status);
  const finished = repair.status === 'completed';
  // A closed request shows the steps it did reach, then how it ended. A finished one has every step ticked.
  const rows = REPAIR_STEPS.map((key, index) => ({ key, label: labels[index],
    state: closed ? (reached[key] ? 'done' : 'skip') : index < current || finished ? 'done' : index === current ? 'now' : 'todo' }))
    .filter((row) => row.state !== 'skip');
  if (closed) rows.push({ key: 'lost', label: t('Pedido fechado', 'Request closed'), state: 'closed' });
  return (
    <ol data-testid="repair-timeline">
      {rows.map((row, index) => (
        <li key={row.key} className="flex gap-3.5" data-state={row.state} data-testid={`track-step-${row.key}`}>
          <div className="flex flex-col items-center">
            <span className={`grid h-6 w-6 shrink-0 place-items-center rounded-full border-[2.5px] ${
              row.state === 'done' ? 'border-teal bg-teal text-white' : row.state === 'now' ? 'border-teal bg-white shadow-[0_0_0_4px_#0e5b5226]'
                : row.state === 'closed' ? 'border-mute bg-mute' : 'border-line bg-white'}`}>
              {row.state === 'done' && <Check size={13} strokeWidth={3.2} />}
            </span>
            {index < rows.length - 1 && <span className={`w-[2.5px] grow ${row.state === 'done' ? 'bg-teal' : 'bg-line'}`} style={{ minHeight: 22 }} />}
          </div>
          <div className={`min-w-0 flex-1 ${index < rows.length - 1 ? 'pb-4' : ''}`}>
            <p className={`leading-6 ${row.state === 'now' ? 'font-extrabold text-teal-deep' : row.state === 'todo' ? 'text-mute' : 'font-semibold'}`}>{row.label}</p>
            {reached[row.key] && row.state !== 'todo' && <p className="num text-sm text-mute">{dateTime(reached[row.key], lang)}</p>}
            {(row.state === 'now' || (finished && row.key === 'completed')) && <p className="mt-1 text-sm leading-snug">{repairNextText(repair.status, t)}</p>}
            {row.state === 'closed' && <p className="mt-1 text-sm leading-snug text-mute">{repairNextText('lost', t)}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}

export default function RepairDetail() {
  const { id } = useParams();
  const { t, lang, user, config } = useApp();
  const [repair, setRepair] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async (quiet) => {
    if (!quiet) setBusy(true);
    try {
      setRepair(await Api.repair(id));
      setError('');
    } catch (problem) {
      if (!quiet) setError(errorText(problem, t));
    } finally {
      setBusy(false);
    }
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!user) return undefined;
    load(false);
    // Coming back to the app (after a notification, or from a call with the shop) shows the latest step.
    const onShow = () => { if (document.visibilityState === 'visible') load(true); };
    document.addEventListener('visibilitychange', onShow);
    return () => document.removeEventListener('visibilitychange', onShow);
  }, [user, load]);

  if (!user) return <Navigate to="/account/login" replace state={{ next: `/repairs/${id}` }} />;

  const { store } = config;
  const device = repair && deviceByValue(repair.device);
  const issue = repair && issueByValue(repair.issue);
  const about = repair ? t(`Olá Glenntek, é sobre o pedido de reparação ${repair.reference}.`, `Hello Glenntek, this is about repair request ${repair.reference}.`) : '';
  const whatsapp = store.whatsapp ? `https://wa.me/${digits(store.whatsapp)}?text=${encodeURIComponent(about)}` : null;

  return (
    <Screen title={repair ? `${t('Reparação', 'Repair')} ${repair.reference}` : t('Reparação', 'Repair')}
      action={repair && (
        <button type="button" onClick={() => load(false)} disabled={busy} aria-label={t('Atualizar', 'Refresh')} data-testid="repair-refresh"
          className="mr-1 grid h-11 w-11 place-items-center rounded-full active:bg-bench">
          <RefreshCw size={20} className={busy ? 'animate-spin' : ''} />
        </button>
      )}>
      {error && <Notice tone="alert">{error}</Notice>}
      {!repair && !error && <Loading />}
      {repair && (
        <div className="pt-1" data-testid="repair-detail">
          <RepairTicket repair={repair} />

          {repair.status === 'ready' && (
            <Card className="mt-4 p-4" data-testid="repair-collect">
              <h2 className="text-lg font-extrabold">{t('Levantar na loja', 'Collect at the shop')}</h2>
              <p className="mt-2 flex gap-2.5"><MapPin size={19} className="mt-0.5 shrink-0 text-teal" />{store.address}</p>
              <p className="mt-1 pl-[29px] text-mute">{lang === 'en' ? (store.hours_en || store.hours) : store.hours}</p>
              <p className="mt-3 rounded-xl bg-bench px-3 py-2.5 text-sm">{t(`Diga a referência ${repair.reference} ao balcão.`, `Give the reference ${repair.reference} at the counter.`)}</p>
              {store.maps_url && <a href={store.maps_url} target="_blank" rel="noopener noreferrer" className="btn btn-quiet btn-small mt-3 w-full">{t('Como chegar', 'Directions')}</a>}
            </Card>
          )}

          <SectionTitle>{t('Acompanhar', 'Progress')}</SectionTitle>
          <Card className="p-4"><Timeline repair={repair} /></Card>

          <SectionTitle>{t('O seu pedido', 'Your request')}</SectionTitle>
          <Card className="px-4 py-1">
            <dl className="divide-y divide-line">
              <div className="flex justify-between gap-4 py-3"><dt className="text-mute">{t('Equipamento', 'Device')}</dt>
                <dd className="text-right font-semibold">{[device ? (lang === 'en' ? device.en : device.pt) : repair.device, repair.brand, repair.model].filter(Boolean).filter((x, i, all) => all.indexOf(x) === i).join(' · ')}</dd></div>
              <div className="flex justify-between gap-4 py-3"><dt className="text-mute">{t('Problema', 'Problem')}</dt>
                <dd className="text-right font-semibold">{issue ? (lang === 'en' ? issue.en : issue.pt) : repair.issue}</dd></div>
              {repair.description && <div className="py-3"><dt className="text-mute">{t('O que nos contou', 'What you told us')}</dt><dd className="mt-1 whitespace-pre-line">{repair.description}</dd></div>}
              <div className="flex justify-between gap-4 py-3"><dt className="text-mute">{t('Pedido em', 'Requested on')}</dt><dd className="num font-semibold">{dateOnly(repair.created_at, lang)}</dd></div>
            </dl>
          </Card>

          <SectionTitle>{t('Falar com a loja', 'Talk to the shop')}</SectionTitle>
          <p className="-mt-1 mb-3 text-sm text-mute">{t('Sobre este pedido. A referência segue na mensagem.', 'About this request. The reference goes in the message.')}</p>
          <div className="flex gap-2">
            {store.phone && <a href={`tel:${store.phone.replace(/\s/g, '')}`} className="btn btn-primary btn-small flex-1" data-testid="repair-call"><Phone size={17} />{t('Ligar', 'Call')}</a>}
            {whatsapp && <a href={whatsapp} target="_blank" rel="noopener noreferrer" className="btn btn-soft btn-small flex-1" data-testid="repair-whatsapp"><MessageCircle size={17} />WhatsApp</a>}
          </div>
        </div>
      )}
    </Screen>
  );
}
