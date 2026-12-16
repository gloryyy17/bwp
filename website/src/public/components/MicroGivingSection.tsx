import { useState } from "react";
import { MICRO_GIVING_MEDIA } from "../data/content";
import type { PublicRoute } from "../types";
import { SmartImage } from "./SmartImage";

interface MicroGivingSectionProps {
  onNavigate: (route: PublicRoute) => void;
}

const DAILY_OPTIONS = [1, 2, 5, 10];

export function MicroGivingSection({ onNavigate }: MicroGivingSectionProps) {
  const [dailyRupees, setDailyRupees] = useState<number>(1);

  const monthlyEquivalent = dailyRupees * 30;
  const yearlyEquivalent = dailyRupees * 365;

  return (
    <section className="bwp-section bwp-section-tint" id="micro-giving">
      <div className="bwp-container">
        <div className="bwp-micro-grid">
          <div className="bwp-micro-media">
            <SmartImage
              src={MICRO_GIVING_MEDIA.imageUrl}
              alt={MICRO_GIVING_MEDIA.imageAlt}
              className="bwp-micro-img"
            />
            <div className="bwp-micro-quote">
              <span className="bwp-gold-rule" aria-hidden="true" />
              <p>&ldquo;₹1 a day for your village.&rdquo;</p>
            </div>
          </div>

          <div className="bwp-micro-content">
            <span className="bwp-eyebrow">Community Micro-Giving Campaign</span>
            <h2>Small Contributions. Collective Change.</h2>
            <p className="bwp-lead">
              Even a small contribution can become part of something meaningful when communities come
              together. Inspired by the idea of setting aside just ₹1 a day for your village,
              everyday community members can participate in long-term welfare initiatives.
            </p>

            <div className="bwp-calc-card">
              <div className="bwp-calc-header">
                <span>Contribution Equivalent Calculator</span>
                <strong>₹{dailyRupees} / day</strong>
              </div>

              <div className="bwp-calc-pills" role="group" aria-label="Select daily equivalent">
                {DAILY_OPTIONS.map((amt) => (
                  <button
                    key={amt}
                    type="button"
                    className={`bwp-calc-pill ${dailyRupees === amt ? "active" : ""}`}
                    onClick={() => setDailyRupees(amt)}
                  >
                    ₹{amt} / day
                  </button>
                ))}
              </div>

              <div className="bwp-calc-results">
                <div className="bwp-calc-box">
                  <span>30-Day Monthly Plan</span>
                  <strong>₹{monthlyEquivalent.toLocaleString("en-IN")}</strong>
                </div>
                <div className="bwp-calc-box">
                  <span>365-Day Yearly Plan</span>
                  <strong>₹{yearlyEquivalent.toLocaleString("en-IN")}</strong>
                </div>
              </div>

              <p className="bwp-calc-note">
                Note: Figures above show contribution equivalents (₹1/day = ₹30 for a 30-day monthly
                plan, or ₹365 for a yearly plan) and do not represent automatic daily bank
                deductions.
              </p>
            </div>

            <div className="bwp-cta-row">
              <a
                href="/donate"
                className="bwp-btn bwp-btn-primary"
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate("/donate");
                }}
              >
                Donate Now
              </a>
              <a
                href="/transparency"
                className="bwp-btn bwp-btn-outline"
                onClick={(e) => {
                  e.preventDefault();
                  onNavigate("/transparency");
                }}
              >
                See How Funds Are Used
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
