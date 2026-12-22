import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { ArrowRight, Bell, LayoutDashboard, LockKeyhole, LogOut, RefreshCw, ShieldCheck } from 'lucide-react';
import { BrandLogo } from '../components/brand/BrandLogo';
import { DashboardStats } from '../components/dashboard/DashboardStats';
import { ReviewWorkflow } from '../components/dashboard/ReviewWorkflow';
import {
  clearAccessToken,
  getAccessToken,
  isApiConfigured,
  listCandidates,
  setAccessToken,
} from '../services/api';
import type { CandidateRecord } from '../services/api';
import type { Page } from '../types';

export function DashboardPage({ onNavigate }: { onNavigate: (page: Page) => void }) {
  const [tab, setTab] = useState<'overview' | 'workflow'>('overview');
  const [tokenInput, setTokenInput] = useState('');
  const [authenticated, setAuthenticated] = useState(() => Boolean(getAccessToken()));
  const [candidates, setCandidates] = useState<CandidateRecord[] | null>(null);
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState('');

  const loadCandidates = useCallback(async () => {
    if (!isApiConfigured || !getAccessToken()) return;
    setLoading(true);
    setApiError('');
    try {
      const data = await listCandidates();
      setCandidates(data);
    } catch (err) {
      setApiError(err instanceof Error ? err.message : 'Unable to load candidates.');
      setCandidates(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isApiConfigured && authenticated) {
      void loadCandidates();
    }
  }, [authenticated, loadCandidates]);

  function handleSignIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!tokenInput.trim()) return;
    setAccessToken(tokenInput);
    setTokenInput('');
    setAuthenticated(true);
  }

  function handleSignOut() {
    clearAccessToken();
    setAuthenticated(false);
    setCandidates(null);
    setApiError('');
  }

  const isLive = isApiConfigured && authenticated && candidates !== null;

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
            <strong>{isLive ? 'Konekte ak API H-POP (sesyon prive).' : 'Demonstrasyon sèlman — pa gen aksè administratè reyèl.'}</strong>
            <p>
              {isApiConfigured
                ? 'Antre yon Supabase Bearer JWT ki gen otorizasyon pou chaje done reyèl yo (sere nan sessionStorage pou tab sa a sèlman).'
                : 'Mete VITE_API_BASE_URL nan .env pou konekte dashboard la ak backend FastAPI a.'}
            </p>
          </div></div>

          {isApiConfigured && (
            <div className="dashboard-panel" style={{ marginBottom: '1.5rem' }}>
              {authenticated ? (
                <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center', flexWrap: 'wrap' }}>
                  <span className="status-chip">Sesyon Bearer aktif</span>
                  <button className="button button-back" type="button" onClick={() => void loadCandidates()} disabled={loading}>
                    <RefreshCw size={16} /> {loading ? 'Ap chaje...' : 'Rafrechi'}
                  </button>
                  <button className="button button-back" type="button" onClick={handleSignOut}>
                    <LogOut size={16} /> Dekonekte
                  </button>
                </div>
              ) : (
                <form onSubmit={handleSignIn} style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
                  <input
                    type="password"
                    value={tokenInput}
                    onChange={(event) => setTokenInput(event.target.value)}
                    placeholder="Cole Supabase Bearer JWT ou"
                    autoComplete="off"
                    style={{ flex: '1 1 280px' }}
                  />
                  <button className="button button-primary" type="submit">Konekte</button>
                </form>
              )}
              {apiError && <div className="form-error" role="alert" style={{ marginTop: '0.75rem' }}>{apiError}</div>}
            </div>
          )}

          <div className="dashboard-head">
            <div><span className="eyebrow">OPERASYON KONPETISYON AN</span><h2>Yon vizyon klè. Yon ekip prepare.</h2></div>
            <button className="button button-primary" onClick={() => onNavigate('audition')}>Wè fòm kandida <ArrowRight size={18}/></button>
          </div>
          <DashboardStats candidateCount={candidates?.length} isLive={isLive} />
          <div className="dashboard-columns">
            <article className="dashboard-panel">
              <div className="dashboard-tabs" role="group" aria-label="Seksyon dashboard">
                <button className={tab === 'overview' ? 'active' : ''} onClick={() => setTab('overview')}><LayoutDashboard size={17}/> Apèsi</button>
                <button className={tab === 'workflow' ? 'active' : ''} onClick={() => setTab('workflow')}><ShieldCheck size={17}/> Pwosesis revizyon</button>
              </div>
              {tab === 'overview' ? (
                candidates && candidates.length > 0 ? (
                  <div style={{ overflowX: 'auto' }}>
                    <table style={{ width: '100%', borderCollapse: 'collapse' }}>
                      <thead>
                        <tr>
                          <th style={{ textAlign: 'left', padding: '0.5rem' }}>Non</th>
                          <th style={{ textAlign: 'left', padding: '0.5rem' }}>Laj</th>
                          <th style={{ textAlign: 'left', padding: '0.5rem' }}>Vil</th>
                          <th style={{ textAlign: 'left', padding: '0.5rem' }}>Talan</th>
                        </tr>
                      </thead>
                      <tbody>
                        {candidates.map((row) => (
                          <tr key={row.id}>
                            <td style={{ padding: '0.5rem' }}>{row.full_name}</td>
                            <td style={{ padding: '0.5rem' }}>{row.age}</td>
                            <td style={{ padding: '0.5rem' }}>{row.city_commune}</td>
                            <td style={{ padding: '0.5rem' }}>{row.talent_category}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <div className="dashboard-empty"><Bell size={35}/>
                    <h3>{isLive ? 'Poko gen kandidati' : 'Done reyèl yo poko konekte'}</h3>
                    <p>
                      {isLive
                        ? 'Backend la pa retounen okenn kandidati pou kounye a.'
                        : 'Apèsi a pare pou resevwa estatistik, kandidati, verifikasyon NatCash/MonCash/LajanCash ak rapò evalyasyon apre koneksyon yon backend sekirize.'}
                    </p>
                    <div className="status-chip">
                      {isLive ? 'Konekte ak backend FastAPI' : 'Pa gen done demonstrasyon ki pase pou done reyèl'}
                    </div>
                  </div>
                )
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
