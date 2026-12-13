import { ArrowUpRight, Check, ShieldCheck, Ticket } from 'lucide-react';
import { competition } from '../../data/competition';
import type { Page } from '../../types';

export function ParticipationRules({ onNavigate }: { onNavigate: (page: Page) => void }) {
  return (
    <section id="participation-rules" className="section participation-section">
      <div className="container">
        <div className="participation-heading">
          <span className="eyebrow">KONDISYON POU PATISIPE</span>
          <h2>DE KATEGORI. <em>YON SÈL RÈV.</em></h2>
          <p>Li kondisyon patisipasyon yo anvan ou ranpli fòm enskripsyon an.</p>
        </div>
        <div className="fees-grid">
          {competition.groups.map((group) => (
            <article className="fee-card" key={group.id}>
              <div className="fee-card-upper"><Ticket size={24}/><span>{group.label}</span></div>
              <h3>{group.ages}</h3>
              <p>Frè enskripsyon</p>
              <strong>{group.fee} <small>HTG</small></strong>
              <button className="button button-primary" onClick={() => onNavigate('audition')}>
                Chwazi kategori sa a <ArrowUpRight size={17}/>
              </button>
            </article>
          ))}
        </div>
        <div className="conditions-layout">
          <div className="conditions-panel">
            <h3>Sa w bezwen pou patisipe</h3>
            <div className="condition-list">
              {competition.conditions.map((condition) => (
                <div key={condition}><Check size={19}/><span>{condition}</span></div>
              ))}
            </div>
          </div>
          <div className="minor-protection-panel">
            <ShieldCheck size={34}/>
            <h3>Pou kandida ki poko gen 18 an</h3>
            <p>Paran oswa responsab legal la dwe bay otorizasyon li. Fichye kandida yo dwe rete prive, epi ekip odisyon otorize sèlman dwe gen aksè.</p>
            <p>Frè enskripsyon an se pou pwosesis rekritman an. Li <strong>pa garanti</strong> yon plas pami 50 kandida yo.</p>
          </div>
        </div>
      </div>
    </section>
  );
}
