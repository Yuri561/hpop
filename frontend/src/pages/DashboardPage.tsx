import { useState } from 'react';
import { ArrowRight, Bell, LayoutDashboard, LockKeyhole, ShieldCheck } from 'lucide-react';
import { BrandLogo } from '../components/brand/BrandLogo';
import { DashboardStats } from '../components/dashboard/DashboardStats';
import { ReviewWorkflow } from '../components/dashboard/ReviewWorkflow';
import type { Page } from '../types';

export function DashboardPage({ onNavigate }: { onNavigate: (page: Page) => void }) {
  const [tab, setTab] = useState<'overview' | 'workflow'>('overview');

  return (
    <div className="dashboard-page">
      <section className="dashboard-banner">
        <div className="container dashboard-banner-inner">
          <BrandLogo compact />
          <div>
            <span className="eyebrow">H-POP ENTERTAINMENT · ESPAS JESYON</span>
            <h1>Dashboard <em>2027</em></h1>
            <p>Planifikasyon ak jesyon kandidati, pou yon ekip ki gen otorizasyon sèlman.</p>
          </div>
        </div>
      </section>
      <section className="section dashboard-content">
        <div className="container">
          <div className="dashboard-warning"><LockKeyhole size={23} /><div>
            <strong>Demonstrasyon sèlman — pa gen aksè administratè reyèl.</strong>
            <p>Pa gen kandida, resi peman, foto oswa videyo reyèl ki parèt isit. Yon sistèm pwodiksyon bezwen login, wòl otorize, odit, estokaj prive ak verifikasyon paran.</p>
          </div></div>
          <div className="dashboard-head">
            <div><span className="eyebrow">OPERASYON KONPETISYON AN</span><h2>Yon vizyon klè. Yon ekip prepare.</h2></div>
            <button className="button button-primary" onClick={() => onNavigate('audition')}>Wè fòm kandida <ArrowRight size={18}/></button>
          </div>
          <DashboardStats />
          <div className="dashboard-columns">
            <article className="dashboard-panel">
              <div className="dashboard-tabs" role="group" aria-label="Seksyon dashboard">
                <button className={tab === 'overview' ? 'active' : ''} onClick={() => setTab('overview')}><LayoutDashboard size={17}/> Apèsi</button>
                <button className={tab === 'workflow' ? 'active' : ''} onClick={() => setTab('workflow')}><ShieldCheck size={17}/> Pwosesis revizyon</button>
              </div>
              {tab === 'overview' ? (
                <div className="dashboard-empty"><Bell size={35}/><h3>Done reyèl yo poko konekte</h3>
                  <p>Apèsi a pare pou resevwa estatistik, kandidati, verifikasyon NatCash/MonCash ak rapò evalyasyon apre koneksyon yon backend sekirize.</p>
                  <div className="status-chip">Pa gen done demonstrasyon ki pase pou done reyèl</div>
                </div>
              ) : <ReviewWorkflow />}
            </article>
            <aside className="dashboard-panel dashboard-side">
              <h3>Plan seleksyon 2027</h3>
              <div className="target-number">50 <span>plas planifye</span></div>
              <div className="target-bar"><span/><span/></div>
              <div className="target-legend"><span>25 fi</span><span>25 gason</span></div>
              <p>Objektif sa a soti nan plan òganizatè yo. Kritè evalyasyon, jistis, ak règleman ki aplikab yo dwe revize anvan aplikasyon.</p>
              <hr />
              <h3>Orè fòmasyon</h3>
              <div className="schedule-grid"><span><b>12</b> mwa</span><span><b>3</b> jou / semèn</span><span><b>6</b> èdtan / jou</span></div>
              <p>Orè final ak kote aktivite yo poko konfime.</p>
            </aside>
          </div>
        </div>
      </section>
    </div>
  );
}
