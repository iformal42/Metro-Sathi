import DemoBadge from './DemoBadge.jsx';

/** App title bar with the bilingual name and the demo-mode badge. */
export default function Header({ demo }) {
  return (
    <header className="header">
      <div className="header__logo" aria-hidden="true">M</div>
      <div className="header__text">
        <h1 className="header__title">
          Metro Saathi <span className="header__title-local">मेट्रो साथी</span>
        </h1>
        <p className="header__subtitle">Your Pune Metro guide · पुणे मेट्रो</p>
      </div>
      <DemoBadge visible={demo} />
    </header>
  );
}
