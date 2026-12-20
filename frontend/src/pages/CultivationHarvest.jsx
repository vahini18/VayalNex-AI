
import { Link } from "react-router-dom";

export default function CultivationHarvest() {
  return (
    <div className="app">
      <header className="navbar">
        <Link className="brand" to="/">🌱 <span className="brand-name">VayalNex <span>AI</span></span></Link>
        <Link className="secondary-link" to="/">← Back to dashboard</Link>
        <span className="crop-tag">🌶️ Chilli Edition</span>
      </header>
      <main className="section module-page">
        <p className="eyebrow">MODULE 03 · CROP PLANNING</p>
        <h1>Cultivation &amp; Harvest</h1>
        <p className="section-copy">Explore crop-stage guidance and plan harvest activities for chilli cultivation.</p>
        <section className="module-card placeholder-panel">
          <span className="module-status planned">In development</span>
          <h2>Planned capabilities</h2>
          <ul>
            <li>Crop-stage and cultivation guidance</li>
            <li>Harvest-readiness planning</li>
            <li>Harvest timing and cost considerations</li>
          </ul>
          <p className="prediction-notice">Recommendations are not available yet. This workspace will be developed using relevant agricultural data and validated guidance.</p>
        </section>
      </main>
      <footer className="footer">
        <Link className="footer-brand" to="/">VayalNex <span>AI</span></Link>
        <p>Integrated Farmer Decision Support · Chilli prototype</p>
      </footer>
    </div>
  );
}
