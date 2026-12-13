import { MapPin } from 'lucide-react';
import { ImageWithFallback } from '../ui/ImageWithFallback';
import type { Talent } from '../../types';

export function TalentCard({ talent }: { talent: Talent }) {
  return (
    <article className="talent-card">
      <ImageWithFallback src={talent.image} alt={`Ilistrasyon talan ${talent.category}`} />
      <div className="talent-overlay">
        <span className="tag">{talent.category.toUpperCase()}</span>
        <h3>{talent.stageName}</h3>
        <p>{talent.bio}</p>
        <span className="talent-location"><MapPin size={14} /> {talent.city}</span>
      </div>
    </article>
  );
}
