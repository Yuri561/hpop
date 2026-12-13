import { Check, LockKeyhole, Shield, Video, Wallet } from 'lucide-react';

const steps = [
  { title: '01 · Nouvo kandidati', detail: 'Konfime laj, kategori ak enfòmasyon debaz yo.', icon: Check },
  { title: '02 · Otorizasyon minè', detail: 'Verifye konsantman paran/responsab legal pou aplikan ki poko gen 18 an.', icon: Shield },
  { title: '03 · Verifikasyon peman', detail: 'Tcheke referans NatCash/MonCash ak prèv tranzaksyon an ak kont ofisyèl yo.', icon: Wallet },
  { title: '04 · Evalyasyon talan', detail: 'Ekip otorize revize videyo yo epi anrejistre desizyon yo.', icon: Video },
  { title: '05 · Notifikasyon', detail: 'Kontakte kandida yo san ekspoze done yo piblikman.', icon: LockKeyhole },
];

export function ReviewWorkflow() {
  return (
    <div className="workflow-list">
      {steps.map(({ title, detail, icon: Icon }) => (
        <div className="workflow-step" key={title}>
          <div className="workflow-icon"><Icon size={20} /></div>
          <div><h3>{title}</h3><p>{detail}</p></div>
        </div>
      ))}
    </div>
  );
}
