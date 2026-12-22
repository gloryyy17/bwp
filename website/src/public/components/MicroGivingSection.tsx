import { useState } from "react";
import type { PublicRoute } from "../types";

interface MicroGivingSectionProps {
  onNavigate: (route: PublicRoute) => void;
}

type Frequency = "one-time" | "monthly" | "annual";

const TIERS_BY_FREQ: Record<
  Frequency,
  {
    badge: string;
    rate: string;
    amount: string;
    title: string;
    desc: string;
    featured?: boolean;
  }[]
> = {
  "one-time": [
    {
      badge: "Kindness at Home",
      rate: "₹1 / day",
      amount: "₹360",
      title: "Support Your City / Village",
      desc: "A single rupee a day puts notebooks in a child's hands, clean water in a village school, and care within reach of your neighbors.",
    },
    {
      badge: "Heartfelt Impact",
      rate: "₹2 / day",
      amount: "₹720",
      title: "Support Your State",
      desc: "Your ₹2 a day helps build rural mothers' health clinics, lifts smallholder farmers, and opens digital rooms for local youth.",
      featured: true,
    },
    {
      badge: "Shared Solidarity",
      rate: "₹3 / day",
      amount: "₹1,080",
      title: "Support the Nation",
      desc: "With ₹3 a day, you uplift communities across India—sustaining classrooms, planting trees, and preserving living heritage.",
    },
  ],
  monthly: [
    {
      badge: "Kindness at Home",
      rate: "₹1 / day",
      amount: "₹30",
      title: "Support Your City / Village",
      desc: "30-day monthly contribution equivalent—accessible everyday giving toward local schools, clean water, and community care.",
    },
    {
      badge: "Heartfelt Impact",
      rate: "₹2 / day",
      amount: "₹60",
      title: "Support Your State",
      desc: "60 rupees a month equivalent helping sustain primary healthcare camps, farming support, and youth digital literacy.",
      featured: true,
    },
    {
      badge: "Shared Solidarity",
      rate: "₹3 / day",
      amount: "₹90",
      title: "Support the Nation",
      desc: "90 rupees a month equivalent strengthening community welfare across education, enterprise, and monastery support.",
    },
  ],
  annual: [
    {
      badge: "Kindness at Home",
      rate: "₹1 / day",
      amount: "₹365",
      title: "Support Your City / Village",
      desc: "A full 365-day yearly equivalent at ₹1 a day—consistent, collective support for rural education and local initiatives.",
    },
    {
      badge: "Heartfelt Impact",
      rate: "₹2 / day",
      amount: "₹730",
      title: "Support Your State",
      desc: "Yearly equivalent at ₹2 a day supporting maternal care clinics, solar classrooms, and resilient agricultural co-ops.",
      featured: true,
    },
    {
      badge: "Shared Solidarity",
      rate: "₹3 / day",
      amount: "₹1,095",
      title: "Support the Nation",
      desc: "Yearly equivalent at ₹3 a day empowering long-term community development across all six BWP sectors.",
    },
  ],
};

export function MicroGivingSection({ onNavigate }: MicroGivingSectionProps) {
  const [frequency, setFrequency] = useState<Frequency>("one-time");
  const [customAmount, setCustomAmount] = useState<string>("");

  const tiers = TIERS_BY_FREQ[frequency];

  return (
    <section className="bwp-section bwp-section-white" id="micro-giving">
      <div className="bwp-container">
        <div className="bwp-section-header-center">
          <span className="bwp-eyebrow-plain">
            Compassionate Micro-Giving &middot; ₹1 Per Day
          </span>
          <h2>
            Small Contributions.
            <br />
            Massive Transformation.
          </h2>
          <p className="bwp-lead">
            Just ₹1 a day can help a child stay in school, bring care to a rural mother, or nourish
            a family&apos;s harvest. Choose a gift that speaks to your heart.
          </p>
        </div>

        <div className="bwp-freq-wrap">
          <div className="bwp-freq-tablist" role="tablist" aria-label="Donation frequency">
            {(
              [
                { id: "one-time", label: "One-time" },
                { id: "monthly", label: "Monthly" },
                { id: "annual", label: "Annual" },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={frequency === tab.id}
                className={`bwp-freq-tab ${frequency === tab.id ? "active" : ""}`}
                onClick={() => setFrequency(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        <div className="bwp-tiers-grid">
          {tiers.map((tier) => (
            <article
              key={tier.title}
              className={`bwp-tier-card ${tier.featured ? "is-featured" : ""}`}
            >
              <div>
                <div className="bwp-tier-top">
                  <span className="bwp-tier-badge">{tier.badge}</span>
                  <span className="bwp-tier-rate">{tier.rate}</span>
                </div>
                <div className="bwp-tier-amount">{tier.amount}</div>
                <h3>{tier.title}</h3>
                <p>{tier.desc}</p>
              </div>

              <button
                type="button"
                className={`bwp-btn bwp-tier-btn ${
                  tier.featured ? "bwp-btn-white" : "bwp-btn-soft"
                }`}
                onClick={() => onNavigate("/donate")}
              >
                Give {tier.amount} with Care &rarr;
              </button>
            </article>
          ))}
        </div>

        <div className="bwp-custom-bar">
          <div>
            <strong>Custom Contribution Amount</strong>
            <span>Suggested: ₹360 · ₹720 · ₹1,080 (contribution equivalents)</span>
          </div>
          <div className="bwp-custom-actions">
            <input
              type="number"
              min="1"
              placeholder="₹ Custom amount"
              aria-label="Custom contribution amount in rupees"
              value={customAmount}
              onChange={(e) => setCustomAmount(e.target.value)}
            />
            <button
              type="button"
              className="bwp-btn bwp-btn-primary"
              onClick={() => onNavigate("/donate")}
            >
              Proceed to Donate &rarr;
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
