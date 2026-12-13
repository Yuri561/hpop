import { AlertCircle, CheckCircle2, CreditCard, LockKeyhole } from 'lucide-react';
import { payments } from '../../data/competition';

export function PaymentInstructions({ fee }: { fee: number }) {
  const ready = Boolean(payments.natcash.number || payments.moncash.number);

  return (
    <div className="payment-instructions">
      <div className="payment-amount">
        <CreditCard size={25}/>
        <div><small>FRÈ ENSKRIPSYON</small><strong>{fee.toLocaleString('fr-HT')} HTG</strong></div>
      </div>
      <h4>Metòd peman H-POP</h4>
      <div className="payment-providers">
        {Object.values(payments).map((provider) => (
          <div className="provider-card" key={provider.label}>
            <strong>{provider.label}</strong>
            <span>{provider.number || 'Nimewo ofisyèl ap vini'}</span>
            {provider.holder && <small>Non kont: {provider.holder}</small>}
          </div>
        ))}
      </div>
      {ready ? (
        <p className="payment-note"><CheckCircle2 size={17}/> Verifye non benefisyè a ak ekip H-POP anvan ou voye lajan.</p>
      ) : (
        <p className="payment-warning"><AlertCircle size={19}/> <span>Nimewo NatCash ak MonCash ofisyèl yo poko antre. <strong>Pa voye peman</strong> toutotan H-POP pa pibliye epi konfime enfòmasyon benefisyè yo.</span></p>
      )}
      <p className="payment-note"><LockKeyhole size={16}/> Nan demo sa a ou ka teste chan pou prèv peman an, men okenn ekran peman pa voye sou entènèt.</p>
    </div>
  );
}
