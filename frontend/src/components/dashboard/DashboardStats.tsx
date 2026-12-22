import { ClipboardList, Clock3, CheckCircle2, ShieldCheck } from 'lucide-react';

export function DashboardStats({
  candidateCount,
  isLive = false,
}: {
  candidateCount?: number;
  isLive?: boolean;
}) {
  const cards = [
    {
      title: 'Kandidati resevwa',
      value: candidateCount !== undefined ? String(candidateCount) : '—',
      icon: ClipboardList,
      sub: isLive ? 'Done reyèl depi API la' : 'Konekte backend pou done reyèl',
    },
    { title: 'Ap tann verifikasyon', value: '—', icon: Clock3, sub: 'Prèv peman ak dokiman' },
    { title: 'Evalyasyon fini', value: '—', icon: CheckCircle2, sub: 'Apre egzamen ekip la' },
    { title: 'Pwoteksyon done', value: 'Prive', icon: ShieldCheck, sub: 'Kontwòl aksè obligatwa' },
  ];

  return (
    <div className="dashboard-stats">
      {cards.map(({ title, value, icon: Icon, sub }) => (
        <article className="dashboard-stat" key={title}>
          <span><Icon size={22} /></span>
          <p>{title}</p>
          <strong>{value}</strong>
          <small>{sub}</small>
        </article>
      ))}
    </div>
  );
}
