import { LockKeyhole, ShieldCheck, Ticket, Video } from 'lucide-react';
import { AuditionForm } from '../components/talent/AuditionForm';
import { FAQSection } from '../components/faq/FAQSection';
import { ParticipationRules } from '../components/competition/ParticipationRules';
import type { Page } from '../types';

export function AuditionPage({ onNavigate }: { onNavigate: (page: Page) => void }) {
  return (
    <>
      <section className="page-hero">
        <div className="container">
          <span className="eyebrow">H-POP TALENT COMPETITION 2027</span>
          <h1>TALAN OU. <em>SÈN NAN AP TANN OU.</em></h1>
          <p>Enskripsyon pou jèn ayisyen ki gen 12–25 an. Yon demo prive pou prezante pwosesis rekritman an.</p>
        </div>
      </section>
      <section className="section audition-section">
        <div className="container audition-layout">
          <aside className="audition-aside">
            <div className="audition-aside-panel">
              <span className="eyebrow">50 KANDIDA AP GEN YON CHANS</span>
              <h2>OU GEN TALAN.<br/><em>NOU VLE WÈ LI.</em></h2>
              <p>Kandida yo ap pase nan plizyè etap evalyasyon. Pa bezwen eksperyans pwofesyonèl, men motivasyon ak disiplin enpòtan.</p>
              <div className="audition-aside-list">
                <span><Ticket/> 12–15 an: 250 HTG • 16–25 an: 500 HTG</span>
                <span><Video/> Foto san filtè ak videyo talan</span>
                <span><ShieldCheck/> Konsantman paran pou minè</span>
                <span><LockKeyhole/> Pa gen transfè fichye nan demo sa a</span>
              </div>
            </div>
            <div className="notice">
              <ShieldCheck size={24}/>
              <span>Nimewo peman ofisyèl yo poko konfigire. Pa voye lajan sou okenn nimewo ou pa verifye dirèk ak H-POP.</span>
            </div>
          </aside>
          <AuditionForm/>
        </div>
      </section>
      <ParticipationRules onNavigate={onNavigate}/>
      <FAQSection/>
    </>
  );
}
