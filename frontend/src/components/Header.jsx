/**
 * Top bar showing the bilingual Metro Saathi title so first-time riders
 * immediately recognize the app in both English and Devanagari.
 */
export default function Header() {
  return (
    <header className="header">
      <div className="header-brand">
        <span className="header-dot" aria-hidden="true" />
        <div>
          <h1 className="header-title">Metro Saathi · मेट्रो साथी</h1>
          <p className="header-subtitle">Pune Metro guide in Marathi, Hindi &amp; English</p>
        </div>
      </div>
    </header>
  );
}
