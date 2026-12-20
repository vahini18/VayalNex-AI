
import { BrowserRouter, Routes, Route } from "react-router-dom";
import Dashboard from "./pages/Dashboard";
import DiseaseDetection from "./pages/DiseaseDetection";
import SoilIntelligence from "./pages/SoilIntelligence";
import CultivationHarvest from "./pages/CultivationHarvest";
import MarketIntelligence from "./pages/MarketIntelligence";
import "./App.css";

function NotFound() {
  return (
    <main className="section module-page">
      <h1>Page not found</h1>
      <a className="primary-button" href="/">Back to dashboard</a>
    </main>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/disease-detection" element={<DiseaseDetection />} />
        <Route path="/soil-intelligence" element={<SoilIntelligence />} />
        <Route path="/cultivation-harvest" element={<CultivationHarvest />} />
        <Route path="/market-intelligence" element={<MarketIntelligence />} />
        <Route path="*" element={<NotFound />} />
      </Routes>
    </BrowserRouter>
  );
}
