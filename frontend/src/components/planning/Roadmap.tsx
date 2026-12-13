import { roadmap } from '../../data/site';
import { SectionHeading } from '../ui/SectionHeading';

export function Roadmap() {
  return (
    <section className="section roadmap-section">
      <div className="container">
        <SectionHeading
          eyebrow="FEY DE WOUT 2027"
          title="Soti nan plan rive nan aksyon."
          description="Kat etap pou n konstwi baz H-POP, rasanble resous epi teste premye aktivite nou yo. Sa se yon plan pwopoze, pa dat ki deja konfime."
        />
        <div className="roadmap-grid">
          {roadmap.map((item) => (
            <article className="roadmap-card" key={item.phase}>
              <div className="roadmap-top"><span>{item.phase}</span><span>{item.period}</span></div>
              <h3>{item.title}</h3>
              <p>{item.body}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
