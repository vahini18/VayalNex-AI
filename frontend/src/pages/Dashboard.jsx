
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

const API_URL = "http://127.0.0.1:8000";

const modules = [
  {
    number: "01",
    icon: "◉",
    title: "Disease Detection",
    description: "Identify potential chilli-leaf conditions using image classification.",
    status: "AI model integrated",
    path: "/disease-detection",
  },
  {
    number: "02",
    icon: "✳",
    title: "Soil Intelligence",
    description: "Explore soil measurements and nutrient insights.",
    status: "In development",
    path: "/soil-intelligence",
  },
  {
    number: "03",
    icon: "♧",
    title: "Cultivation & Harvest",
    description: "Plan crop-stage activities and harvest decisions.",
    status: "In development",
    path: "/cultivation-harvest",
  },
  {
    number: "04",
    icon: "↗",
    title: "Market Intelligence",
    description: "Explore chilli price trends and market-return decisions.",
    status: "In development",
    path: "/market-intelligence",
  },
];

function Header() {
  return (
    <header className="navbar">
      <Link className="brand" to="/" aria-label="VayalNex AI home">
        <span className="brand-icon" aria-hidden="true">🌱</span>
        <span className="brand-name">VayalNex <span>AI</span></span>
      </Link>
      <nav className="nav-links" aria-label="Main navigation">
        <a href="#modules">Modules</a>
        <a href="#about">About</a>
      </nav>
      <span className="crop-tag">🌶️ Chilli Edition</span>
    </header>
  );
}

export default function Dashboard() {
  const [apiStatus, setApiStatus] = useState("Checking...");
  const [modelLoaded, setModelLoaded] = useState(false);

  useEffect(() => {
    let active = true;

    fetch(`${API_URL}/api/health`)
      .then((response) => {
        if (!response.ok) throw new Error("Backend unavailable");
        return response.json();
      })
      .then((data) => {
        if (!active) return;
        setApiStatus(data.status === "healthy" ? "Connected" : "Unavailable");
        setModelLoaded(data.disease_model_loaded === true);
      })
      .catch(() => {
        if (active) {
          setApiStatus("Unavailable");
          setModelLoaded(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="app">
      <Header />

      <main>
        <section className="hero" id="home">
          <div className="hero-content">
            <div className="eyebrow">
              <span className="eyebrow-line" />
              AGRICULTURE · INTELLIGENCE · DECISIONS
            </div>
            <h1>Smarter farming.<br /><span>Stronger harvests.</span></h1>
            <p className="hero-copy">
              One connected workspace for chilli crop health, cultivation
              guidance and market intelligence — designed to support better
              farming decisions.
            </p>
            <div className="hero-actions">
              <a className="primary-button" href="#modules">
                Explore farmer tools ↗
              </a>
              <a className="secondary-link" href="#about">
                Discover the approach
              </a>
            </div>
            <div className="hero-note">
              <span className="note-check">✓</span>
              Chilli-focused agricultural decision support
            </div>
          </div>

          <div className="hero-visual" aria-label="Crop intelligence illustration">
            <div className="visual-orbit orbit-one" />
            <div className="visual-orbit orbit-two" />
            <div className="visual-center">
              <div className="visual-leaf">🌿</div>
              <span className="visual-label">CROP INTELLIGENCE</span>
              <strong>Grow with insight.</strong>
              <span className="visual-caption">From leaf to market</span>
            </div>
            <div className="floating-chip chip-top">
              <span className="chip-icon">✳</span>
              <span><strong>Crop health</strong><small>AI model integrated</small></span>
            </div>
            <div className="floating-chip chip-bottom">
              <span className="chip-icon">↗</span>
              <span><strong>Market insights</strong><small>Price module planned</small></span>
            </div>
          </div>
        </section>

        <section className="status-wrap" aria-live="polite">
          <div className="status-panel">
            <div className="status-main">
              <span className={`status-indicator ${apiStatus === "Connected" ? "online" : ""}`} />
              <div>
                <strong>System connection</strong>
                <span className="status-subtitle">
                  FastAPI backend · {modelLoaded ? "Disease model loaded" : "Checking disease model"}
                </span>
              </div>
            </div>
            <span className={`connection-state ${apiStatus === "Connected" ? "connected" : "not-connected"}`}>
              <span className="connection-dot" />{apiStatus}
            </span>
          </div>
        </section>

        <section className="section modules-section" id="modules">
          <div className="section-heading">
            <div>
              <p className="eyebrow">THE FARMER WORKSPACE</p>
              <h2>Choose your workspace.</h2>
              <p className="section-copy">
                Open a dedicated tool for each stage of chilli cultivation.
              </p>
            </div>
            <span className="section-count">04 MODULES</span>
          </div>

          <div className="module-grid">
            {modules.map((module) => (
              <Link className="module-card module-card-link" to={module.path} key={module.number}>
                <div className="module-card-top">
                  <span className="module-number">{module.number}</span>
                  <span className="module-icon" aria-hidden="true">{module.icon}</span>
                </div>
                <h3>{module.title}</h3>
                <p className="module-description">{module.description}</p>
                <span className={`module-status ${module.number === "01" ? "progress" : "planned"}`}>
                  <span className="status-mini-dot" />
                  {module.number === "01" && !modelLoaded ? "Model unavailable" : module.status}
                </span>
                <div className="module-card-footer">
                  <span>Open module</span><span aria-hidden="true">↗</span>
                </div>
              </Link>
            ))}
          </div>
        </section>

        <section className="approach-section" id="about">
          <div className="approach-inner">
            <div className="approach-intro">
              <p className="eyebrow">THE VAYALNEX APPROACH</p>
              <h2>From crop observations to informed decisions.</h2>
              <p>
                The goal is to combine agricultural data, validated machine
                learning and explainable insights in one farmer-focused system.
              </p>
            </div>
            <div className="approach-steps">
              <article className="approach-step"><span>01</span><div><h3>Observe</h3><p>Collect crop images, soil measurements and farm inputs.</p></div></article>
              <article className="approach-step"><span>02</span><div><h3>Analyse</h3><p>Apply validated models and relevant agricultural data.</p></div></article>
              <article className="approach-step"><span>03</span><div><h3>Compare</h3><p>Present options with limitations and uncertainty clearly.</p></div></article>
            </div>
          </div>
        </section>
      </main>

      <footer className="footer">
        <Link className="footer-brand" to="/">VayalNex <span>AI</span></Link>
        <p>Integrated Farmer Decision Support · Chilli prototype</p>
        <p className="footer-note">
          Disease classification is available. Soil intelligence, cultivation
          guidance and market forecasting remain under development.
        </p>
      </footer>
    </div>
  );
}
