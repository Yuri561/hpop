import logo from '../../../public/logo.png';

interface BrandLogoProps {
  compact?: boolean;
}

export function BrandLogo({ compact = false }: BrandLogoProps) {
  return (
    <span className={`hpop-brand-lockup ${compact ? 'compact' : ''}`}>
      <img src={logo} alt="H-POP — logo ofisyèl" />
      {!compact && (
        <span className="hpop-brand-title">
          HAITIAN POP
          <small>& ENTERTAINMENT</small>
        </span>
      )}
    </span>
  );
}
