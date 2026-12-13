import { CalendarDays, Clock3, Users, GraduationCap } from 'lucide-react';
import { competition } from '../../data/competition';

const facts = [
  { icon: Users, number: '50', label: 'Kandida planifye', detail: '25 fi · 25 gason' },
  { icon: CalendarDays, number: '12', label: 'Mwa konpetisyon', detail: 'Fòmasyon ak evalyasyon' },
  { icon: GraduationCap, number: '3', label: 'Jou chak semèn', detail: 'Pwogram fòmasyon' },
  { icon: Clock3, number: '6', label: 'Èdtan pa jou', detail: 'Orè fòmasyon prevwa' },
];

export function CompetitionFacts() {
  return (
    <section className="facts-section section" aria-label="Chif kle konpetisyon an">
      <div className="container">
        <div className="facts-heading">
          <span className="eyebrow">H-POP TALENT COMPETITION 2027</span>
          <h2>Yon pwogram ki fèt pou <em>devlope talan.</em></h2>
          <p>Men gwo objektif pwogram nan selon plan H-POP. Orè ak dat yo ap konfime ofisyèlman.</p>
        </div>
        <div className="facts-grid">
          {facts.map(({ icon: Icon, number, label, detail }) => (
            <article className="fact-card" key={label}>
              <span className="fact-icon"><Icon size={22} /></span>
              <strong>{number}</strong>
              <h3>{label}</h3>
              <p>{detail}</p>
            </article>
          ))}
        </div>
        <p className="facts-notice">
          Seleksyon an fèt atravè evalyasyon. Frè enskripsyon pa garanti yon plas nan
          {` ${competition.selectedPlaces}`} kandida yo.
        </p>
      </div>
    </section>
  );
}
