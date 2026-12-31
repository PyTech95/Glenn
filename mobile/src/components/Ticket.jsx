// The stub the shop hands over when you leave a device or place an order: what it is on top,
// how far it has got underneath, with the tear line in between.
import { Link } from './Go.jsx';
import { Trace } from './ui.jsx';
import { useApp } from '../lib/store.jsx';
import { euros } from '../lib/format.js';
import { REPAIR_STEPS, issueByValue, orderStatusText, orderSteps, repairStatusText, repairStepLabels } from '../lib/options.js';

function Stub({ to, kind, code, title, status, steps, current, cancelled, finished, testId }) {
  const body = (
    <>
      <div className="px-4 pb-3.5 pt-4">
        <div className="flex items-baseline justify-between gap-3">
          <span className="text-sm font-semibold text-mute">{kind}</span>
          <span className="num text-sm font-extrabold tracking-wide text-blue">{code}</span>
        </div>
        <p className="mt-1 text-lg font-bold leading-snug">{title}</p>
        <p className={`mt-0.5 text-sm ${cancelled ? 'text-mute' : 'text-teal-deep'}`}>{status}</p>
      </div>
      <div className="ticket-cut" />
      <div className="px-4 pb-4 pt-4"><Trace steps={steps} current={current} cancelled={cancelled} finished={finished} /></div>
    </>
  );
  return to
    ? <Link to={to} className="ticket block active:opacity-80" data-testid={testId}>{body}</Link>
    : <div className="ticket" data-testid={testId}>{body}</div>;
}

export function RepairTicket({ repair, to }) {
  const { t, lang } = useApp();
  const issue = issueByValue(repair.issue);
  const what = [repair.model || repair.device, issue ? (lang === 'en' ? issue.en : issue.pt).toLowerCase() : repair.issue].filter(Boolean).join(', ');
  const closed = repair.status === 'lost';
  return (
    <Stub to={to} kind={t('Reparação', 'Repair')} code={repair.reference} title={what} status={repairStatusText(repair.status, t)}
      steps={repairStepLabels(t)} current={Math.max(0, REPAIR_STEPS.indexOf(repair.status))} cancelled={closed} finished={repair.status === 'completed'} testId={`repair-ticket-${repair.reference}`} />
  );
}

export function OrderTicket({ order, to }) {
  const { t, lang } = useApp();
  const { keys, labels } = orderSteps(order, t);
  const count = order.items.reduce((sum, item) => sum + item.qty, 0);
  const title = `${count} ${count === 1 ? t('artigo', 'item') : t('artigos', 'items')}, ${euros(order.total_cents, lang)}`;
  return (
    <Stub to={to} kind={t('Encomenda', 'Order')} code={order.number} title={title} status={orderStatusText(order, t)}
      steps={labels} current={Math.max(0, keys.indexOf(order.status))} cancelled={order.status === 'cancelled'} finished={order.status === 'completed'} testId={`order-ticket-${order.number}`} />
  );
}
