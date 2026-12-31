// "My phone was stolen": what to do, in the order that protects the most.
// The Portuguese specifics (IMEI block by the operators, complaint at PSP / GNR or on the Queixa Eletrónica portal,
// 112 for emergencies) were checked against DECO PROteste and the portal itself in December 2026.
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Copy, ExternalLink, MapPin, PhoneCall, Smartphone, TriangleAlert } from 'lucide-react';
import { Api, errorText } from '../lib/api.js';
import { useApp } from '../lib/store.jsx';
import { ago, mapsLink } from '../lib/format.js';
import { Notice, Screen, Spinner } from '../components/ui.jsx';

const GOOGLE_FIND = 'https://www.google.com/android/find';
const APPLE_FIND = 'https://www.icloud.com/find';
const QUEIXA = 'https://queixaselectronicas.mai.gov.pt';

function Step({ number, title, children }) {
  return (
    <li className="relative pb-7 pl-12 last:pb-0" data-testid={`stolen-step-${number}`}>
      <span className="num absolute left-0 top-0 grid h-9 w-9 place-items-center rounded-full bg-teal text-base font-extrabold text-white" aria-hidden="true">{number}</span>
      <span className="absolute bottom-1 left-[17px] top-10 w-0.5 bg-line" aria-hidden="true" />
      <h2 className="pt-1 text-lg font-extrabold leading-tight">{title}</h2>
      <div className="mt-1.5 space-y-3 text-base leading-snug text-mute">{children}</div>
    </li>
  );
}

function Out({ href, children, testId }) {
  return <a href={href} target="_blank" rel="noopener noreferrer" className="btn btn-quiet btn-small" data-testid={testId}><ExternalLink size={15} />{children}</a>;
}

export default function Stolen() {
  const { t, lang, user, toast } = useApp();
  const navigate = useNavigate();
  const [devices, setDevices] = useState(null);
  const [busy, setBusy] = useState('');

  const load = () => Api.protection().then((data) => setDevices(data.devices)).catch(() => setDevices([]));
  useEffect(() => { if (user) load(); else setDevices(null); }, [user]); // eslint-disable-line react-hooks/exhaustive-deps

  const markLost = async (device) => {
    setBusy(device.id);
    try {
      const result = await Api.markLost(device.id);
      toast(result.push_sent ? t('Marcado como perdido', 'Marked as lost') : t('Marcado. O telemóvel fica a saber assim que tiver internet.', 'Marked. The phone finds out as soon as it is online.'));
      await load();
    } catch (problem) { toast(errorText(problem, t), 'error'); } finally { setBusy(''); }
  };

  const copyDetails = async (device) => {
    const text = [`${t('Telemóvel', 'Phone')}: ${device.name}${device.model ? ` (${device.model})` : ''}`, device.imei && `IMEI: ${device.imei}`, device.imei2 && `IMEI 2: ${device.imei2}`,
      device.serial && `${t('Número de série', 'Serial number')}: ${device.serial}`, device.purchase_date && `${t('Data de compra', 'Bought on')}: ${device.purchase_date}`,
      device.purchase_store && `${t('Loja', 'Shop')}: ${device.purchase_store}`,
      device.last_lat != null && `${t('Última localização', 'Last location')}: ${mapsLink(device.last_lat, device.last_lng)}`].filter(Boolean).join('\n');
    try { await navigator.clipboard.writeText(text); toast(t('Dados copiados', 'Details copied')); } catch { toast(t('Não foi possível copiar.', 'Could not copy.'), 'error'); }
  };

  return (
    <Screen title={t('Telemóvel roubado', 'Stolen phone')}>
      <Notice tone="alert" icon={PhoneCall} title={t('Está em perigo ou o roubo é agora? Ligue 112.', 'In danger, or is it happening now? Call 112.')}>
        {t('Não vá sozinho ao sítio que o mapa indicar. Entregue a localização à polícia.', 'Do not go alone to the place the map shows. Hand the location to the police.')}
      </Notice>

      <ol className="mt-6">
        <Step number={1} title={t('Veja onde está e marque-o como perdido', 'See where it is and mark it as lost')}>
          {!user && (
            <>
              <p>{t('Se o telemóvel tinha a proteção Glenntek ligada, inicie sessão neste para ver a localização e as fotografias.', 'If the phone had Glenntek protection on, sign in on this one to see the location and the photos.')}</p>
              <button type="button" className="btn btn-primary btn-small" onClick={() => navigate('/account/login', { state: { next: '/protection/stolen' } })} data-testid="stolen-login">{t('Iniciar sessão', 'Sign in')}</button>
            </>
          )}
          {user && devices === null && <Spinner />}
          {user && devices && devices.length === 0 && <p>{t('Não tem nenhum telemóvel protegido nesta conta.', 'There is no protected phone in this account.')}</p>}
          {user && devices && devices.map((device) => (
            <div key={device.id} className="rounded-tile border border-line bg-white p-3.5" data-testid={`stolen-device-${device.id}`}>
              <div className="flex items-center gap-3">
                <span className={`grid h-10 w-10 shrink-0 place-items-center rounded-xl ${device.locked ? 'bg-alert-soft text-alert' : 'bg-teal-soft text-teal-deep'}`}><Smartphone size={20} /></span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-base font-bold text-ink">{device.name}</span>
                  <span className="block text-sm">{device.locked ? t('Marcado como perdido', 'Marked as lost')
                    : device.last_located_at ? t(`Localizado ${ago(device.last_located_at, lang)}`, `Located ${ago(device.last_located_at, lang)}`) : t('Ainda sem localização', 'No location yet')}</span>
                </span>
              </div>
              <div className="mt-3 flex flex-col gap-2">
                {!device.locked && <button type="button" className="btn btn-alert btn-small" disabled={busy !== ''} onClick={() => markLost(device)} data-testid={`stolen-lost-${device.id}`}>{busy === device.id ? <Spinner size={16} /> : <TriangleAlert size={16} />}{t('Marcar como perdido', 'Mark as lost')}</button>}
                <button type="button" className="btn btn-quiet btn-small" onClick={() => navigate(`/protection/device/${device.id}`)} data-testid={`stolen-open-${device.id}`}><MapPin size={16} />{t('Ver localização', 'See location')}</button>
              </div>
            </div>
          ))}
          <p>{t('Use também o serviço do próprio telemóvel para o bloquear e mostrar uma mensagem no ecrã. Apagar tudo é o último recurso: depois disso pode deixar de o conseguir localizar.', 'Also use the phone\u2019s own service to lock it and show a message on its screen. Erasing everything is the last resort: after that you may no longer be able to locate it.')}</p>
          <div className="flex flex-wrap gap-2">
            <Out href={GOOGLE_FIND} testId="stolen-google">{t('Android: localizar pela Google', 'Android: find with Google')}</Out>
            <Out href={APPLE_FIND} testId="stolen-apple">{t('iPhone: Encontrar da Apple', 'iPhone: Apple Find My')}</Out>
          </div>
        </Step>

        <Step number={2} title={t('Bloqueie o cartão SIM', 'Block the SIM card')}>
          <p>{t('Ligue para o seu operador e peça o bloqueio do cartão. Quem tiver o seu SIM recebe os códigos que o banco e outras contas enviam por SMS.', 'Call your operator and ask them to block the card. Whoever holds your SIM receives the codes your bank and other accounts send by SMS.')}</p>
          <p>{t('Peça uma segunda via com o mesmo número. O contacto de apoio está na fatura e no site do operador.', 'Ask for a replacement SIM with the same number. The support contact is on your bill and on the operator\u2019s website.')}</p>
        </Step>

        <Step number={3} title={t('Proteja o dinheiro e as contas', 'Protect your money and accounts')}>
          <p>{t('Ligue para o banco e peça para desativar o MB WAY e a app do banco nesse telemóvel.', 'Call your bank and ask them to switch off MB WAY and the banking app on that phone.')}</p>
          <p>{t('Mude a palavra-passe do email e da conta Google ou Apple, e termine aí a sessão do telemóvel roubado.', 'Change the password of your email and of your Google or Apple account, and sign the stolen phone out there.')}</p>
        </Step>

        <Step number={4} title={t('Apresente queixa', 'Report it to the police')}>
          <p>{t('Numa esquadra da PSP, num posto da GNR ou no portal Queixa Eletrónica. Leve o IMEI, a marca e o modelo, a fatura e a última localização conhecida.', 'At a PSP station, a GNR post or on the Queixa Eletrónica portal. Take the IMEI, the make and model, the receipt and the last known location.')}</p>
          <div className="flex flex-wrap gap-2">
            <Out href={QUEIXA} testId="stolen-queixa">{t('Abrir a Queixa Eletrónica', 'Open Queixa Eletrónica')}</Out>
            {user && devices && devices.filter((d) => d.imei || d.serial || d.last_lat != null).map((device) => (
              <button key={device.id} type="button" className="btn btn-soft btn-small" onClick={() => copyDetails(device)} data-testid={`stolen-copy-${device.id}`}><Copy size={15} />{t(`Copiar dados de ${device.name}`, `Copy details of ${device.name}`)}</button>
            ))}
          </div>
        </Step>

        <Step number={5} title={t('Peça o bloqueio do IMEI', 'Ask for the IMEI to be blocked')}>
          <p>{t('Com a queixa na mão, peça ao operador para bloquear o IMEI. O telemóvel deixa de funcionar nas redes móveis em Portugal, e perde valor para quem o roubou.', 'With the police report in hand, ask your operator to block the IMEI. The phone stops working on mobile networks in Portugal, and loses its value to whoever took it.')}</p>
          <p>{t('Os operadores costumam pedir a queixa e a fatura de compra.', 'Operators usually ask for the police report and the purchase receipt.')}</p>
        </Step>

        <Step number={6} title={t('Se tem seguro, avise a seguradora', 'If it is insured, tell the insurer')}>
          <p>{t('Faça-o logo: os prazos para participar um roubo costumam ser curtos. Vão pedir a queixa, o IMEI e a fatura.', 'Do it straight away: the time allowed to report a theft is usually short. They will ask for the police report, the IMEI and the receipt.')}</p>
        </Step>
      </ol>

      <p className="mt-7 rounded-tile bg-bench px-4 py-3.5 text-sm leading-snug text-mute">
        {t('Recuperou o telemóvel? Abra-o em Proteção e marque-o como seguro, para parar a sirene e os alertas.', 'Got the phone back? Open it under Protection and mark it as safe, to stop the siren and the alerts.')}
      </p>
    </Screen>
  );
}
