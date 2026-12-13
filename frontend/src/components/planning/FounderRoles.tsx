import { useState } from 'react';
import { CheckCircle2, Users } from 'lucide-react';
import { founderRoles } from '../../data/site';
import { SectionHeading } from '../ui/SectionHeading';

export function FounderRoles() {
  const [active, setActive] = useState(0);
  const role = founderRoles[active];

  return (
    <section className="section founders-section">
      <div className="container">
        <SectionHeading
          eyebrow="ORGANIZASYON KONPAYI AN"
          title="Chak wòl gen enpòtans."
          description="Yon estrikti depatman pwopoze pou fondatè yo kapab pataje responsablite yo epi rekrite pwofesyonèl etap pa etap."
        />
        <div className="roles-layout">
          <div className="role-tabs" role="tablist" aria-label="Depatman H-POP">
            {founderRoles.map((item, index) => (
              <button
                key={item.title}
                role="tab"
                aria-selected={active === index}
                className={active === index ? 'selected' : ''}
                onClick={() => setActive(index)}
              >
                <span>{String(index + 1).padStart(2, '0')}</span>{item.title}
              </button>
            ))}
          </div>
          <article className="role-detail" role="tabpanel">
            <div className="role-icon"><Users size={30} /></div>
            <span className="eyebrow">RESPONSABLITE PWOPOZE</span>
            <h3>{role.title}</h3>
            <p>{role.detail}</p>
            <div className="role-tasks">
              {role.tasks.map((task) => <span key={task}><CheckCircle2 size={18} /> {task}</span>)}
            </div>
            <small>Responsablite final yo dwe diskite epi valide ant fondatè yo.</small>
          </article>
        </div>
      </div>
    </section>
  );
}
