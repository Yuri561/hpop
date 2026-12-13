import { ArrowUpRight, AudioLines, Clapperboard, GraduationCap, Mic2 } from 'lucide-react';
import { CompetitionFacts } from '../components/competition/CompetitionFacts';
import { CompetitionIntro } from '../components/competition/CompetitionIntro';
import { ParticipationRules } from '../components/competition/ParticipationRules';
import { ImageWithFallback } from '../components/ui/ImageWithFallback';
import { SectionHeading } from '../components/ui/SectionHeading';
import { TalentCard } from '../components/talent/TalentCard';
import { FAQSection } from '../components/faq/FAQSection';
import { photos, programs, talents } from '../data/site';
import type { Page } from '../types';

export function HomePage({ onNavigate }: { onNavigate: (page: Page) => void }) {
  return (
    <>
      <CompetitionIntro onNavigate={onNavigate} />
      <ParticipationRules onNavigate={onNavigate} />
      <CompetitionFacts />
      <div className="marquee"><span>H-POP TALENT COMPETITION 2027 ✦ TALAN OU ✦ POTANSYÈL OU ✦ 50 KANDIDA ✦ AYITI ✦</span></div>
      <section className="section light-section">
        <div className="container">
          <SectionHeading
            eyebrow="TALAN & DEKOUVÈT"
            title="Nouvo vwa. Nouvo mouvman."
            description="Yon espas pou reve, grandi epi prepare premye pèfòmans yo."
            action={<button className="text-link" onClick={() => onNavigate('talents')}>Wè tout talan yo <ArrowUpRight size={18} /></button>}
          />
          <div className="talent-grid">{talents.map((talent) => <TalentCard key={talent.id} talent={talent} />)}</div>
          <p className="demo-caption">Foto ak pwofil sa yo se ilistrasyon. Yo pa reprezante kandida ki enskri vre.</p>
        </div>
      </section>
      <section className="section studio-feature">
        <div className="container feature-grid">
          <div className="feature-copy">
            <span className="eyebrow">H-POP ACADEMY</span>
            <h2>TALAN SAN FÒMASYON? <em>NOU PRAL CHANJE SA.</em></h2>
            <p>Pwogram H-POP yo vize mete konesans, disiplin ak bon ankadreman bò kote talan natirèl yo.</p>
            <div className="feature-points"><span><Mic2 /> Teknik vokal</span><span><AudioLines /> Pwodiksyon mizik</span><span><GraduationCap /> Devlopman atis</span></div>
            <button className="button button-white" onClick={() => onNavigate('academy')}>Eksplore akademi an <ArrowUpRight size={18} /></button>
          </div>
          <div className="feature-image"><ImageWithFallback src={photos.recording} alt="Estidyo pwodiksyon mizik" /></div>
        </div>
      </section>
      <section className="section light-section">
        <div className="container">
          <SectionHeading eyebrow="SA N AP DEVLOPE" title="Yon ekosistèm pou kreyatè." description="Soti nan premye odisyon rive sou sèn nan, chak etap gen valè." />
          <div className="program-grid">
            {programs.map((program, index) => (
              <article className="program-card" key={program.title}>
                <div className="program-card-top"><span className="program-emoji">{program.icon}</span><small>0{index + 1}</small></div>
                <h3>{program.title}</h3><p>{program.detail}</p><span className="program-status">{program.duration}</span>
              </article>
            ))}
          </div>
        </div>
      </section>
      <section className="section show-preview">
        <div className="container show-preview-grid">
          <div><span className="eyebrow">PWOCHEN GRAN ETAP</span><h2>Yon emisyon pou fè tout Ayiti dekouvri nouvo talan yo.</h2><p>Yon konsèp emisyon k ap prepare pou prezante pèfòmans, rakonte istwa atis yo epi kreye enterè piblik la.</p><button className="button button-primary" onClick={() => onNavigate('shows')}><Clapperboard size={19} /> Dekouvri pwojè emisyon an</button></div>
          <ImageWithFallback src={photos.stage} alt="Sèn konsè ak limyè" />
        </div>
      </section>
      <FAQSection />
      <section className="bottom-cta"><div className="container"><span className="eyebrow">OU PARE?</span><h2>Pwochen gwo talan an ka se ou.</h2><button className="button button-primary button-large" onClick={() => onNavigate('audition')}>Gade fòm odisyon an <ArrowUpRight /></button></div></section>
    </>
  );
}
