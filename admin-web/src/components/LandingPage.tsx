import { useEffect, useState } from "react";

interface LandingPageProps {
  onAdminLoginClick: () => void;
}

interface FeaturedCause {
  category: string;
  title: string;
  summary: string;
  imageUrl: string;
  imageAlt: string;
  progress: number;
  raised: string;
  goal: string;
}

const FEATURED_CAUSES: FeaturedCause[] = [
  {
    category: "EDUCATION",
    title: "Vihara Study & Literacy Kits",
    summary:
      "Providing notebooks, solar study lamps, and Marathi/Hindi primers for rural community learning centers.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Tamil_Nadu_school_kids.jpg?width=800",
    imageAlt: "Students learning in a rural school classroom in India",
    progress: 76,
    raised: "₹3,80,000",
    goal: "₹5,00,000",
  },
  {
    category: "HEALTHCARE",
    title: "Mobile Rural Health Camps",
    summary:
      "Funding weekend preventive checkups, diagnostics, and essential medicine kits in underserved rural clusters.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Medical_camp_conducted_by_INHS_Nivarini_at_Puri_in_2010.jpg?width=800",
    imageAlt: "Community medical checkup camp in India",
    progress: 64,
    raised: "₹4,48,000",
    goal: "₹7,00,000",
  },
  {
    category: "NUTRITION",
    title: "Community Dana Kitchen Meals",
    summary:
      "Serving warm, nutritious midday meals for elders, children, and hostel students across rural districts.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Mid-day_meal_at_government_school.jpg?width=800",
    imageAlt: "Children receiving nutritious midday meals at school in India",
    progress: 84,
    raised: "₹4,20,000",
    goal: "₹5,00,000",
  },
  {
    category: "ENTREPRENEURSHIP",
    title: "Rural Craft & Handloom Micro-Enterprises",
    summary:
      "Equipping women-led weaving cooperatives and local artisans with looms, raw yarn, and working capital.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Saree_Weaving_by_Handloom_3.jpg?width=800",
    imageAlt: "Artisan handloom weaving enterprise in rural India",
    progress: 74,
    raised: "₹4,44,000",
    goal: "₹6,00,000",
  },
  {
    category: "FARMING",
    title: "Sustainable Smallholder Farming & Irrigation",
    summary:
      "Supporting community seed banks, drip irrigation kits, and soil-health workshops for rural farmers.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Agriculture_in_Punjab_India.jpg?width=800",
    imageAlt: "Agricultural farmland in India",
    progress: 68,
    raised: "₹5,10,000",
    goal: "₹7,50,000",
  },
  {
    category: "ART & CULTURE",
    title: "Heritage Pottery & Folk Arts Preservation",
    summary:
      "Preserving traditional pottery, community cultural halls, and youth apprenticeships in rural districts.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Potter_at_work,_Jaura,_India.jpg?width=800",
    imageAlt: "Traditional Indian potter shaping clay on a wheel",
    progress: 61,
    raised: "₹2,44,000",
    goal: "₹4,00,000",
  },
  {
    category: "MONASTERY",
    title: "Vihara & Monastery Community Support",
    summary:
      "Maintaining Buddhist viharas, meditation halls, residential study quarters, and daily community dana.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Tawang_Monastery_view.jpg?width=800",
    imageAlt: "Buddhist monastery complex in India",
    progress: 82,
    raised: "₹6,56,000",
    goal: "₹8,00,000",
  },
  {
    category: "IT & DIGITAL ACCESS",
    title: "Community IT Labs & Digital Literacy",
    summary:
      "Building solar-backed computer labs and coding/digital skills centers for students and local micro-IT teams.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Baramati,_Maharashtra,_India._Computers_in_a_lab_03.jpg?width=800",
    imageAlt: "Students using computers in a Maharashtra community lab",
    progress: 55,
    raised: "₹3,30,000",
    goal: "₹6,00,000",
  },
];

const PUBLIC_INVESTMENT_SUMMARY = [
  { label: "Total Contributions", value: "₹34,32,000", note: "Verified ledger credits" },
  { label: "Total Utilized", value: "₹23,10,000", note: "Approved project reports" },
  { label: "Available Balance", value: "₹11,22,000", note: "Held for active causes" },
  { label: "Active Causes", value: "8 Sectors", note: "100% KYC-verified" },
];

const HOW_IT_WORKS = [
  {
    step: "01",
    title: "Referral Onboarding",
    detail: "Members join via a verified community referral code checked server-side.",
  },
  {
    step: "02",
    title: "Private KYC Review",
    detail: "Documents sit in private storage and are reviewed via 5-minute presigned URLs.",
  },
  {
    step: "03",
    title: "Multi-Cause Allocation",
    detail: "Split a single payment across multiple causes in exact integer paise.",
  },
  {
    step: "04",
    title: "Verified Utilization",
    detail: "Public totals update only from verified ledger entries and approved reports.",
  },
];

const ABOUT_MENU_ITEMS = [
  { label: "Our Story", href: "#our-story" },
  { label: "How Your Donation Works", href: "#how-it-works" },
  { label: "Blog", href: "#blog" },
  { label: "Start a Fundraiser", href: "#start-fundraiser" },
  { label: "Join Us", href: "#join-us" },
  { label: "Contact us", href: "#contact-us" },
];

const BLOG_STORIES = [
  {
    tag: "BLOG • EDUCATION",
    title: "Solar Study Lamps Reach 140 Rural Students",
    summary: "Community vihara study circles report higher evening attendance across 6 villages.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/Rural_Village_Children_School_in_Solan_Himachal_Pradesh_India.jpg?width=700",
    imageAlt: "Rural village schoolchildren in India",
  },
  {
    tag: "BLOG • LIVELIHOOD",
    title: "Handloom Co-op Expands to 18 Women Artisans",
    summary: "Verified equipment grants helped double monthly weaving output with zero middlemen.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/A_jacquard_loom_in_Varanasi.jpg?width=700",
    imageAlt: "Traditional handloom weaving setup in India",
  },
  {
    tag: "BLOG • HEALTHCARE",
    title: "Weekend Preventive Screening Camp Summary",
    summary: "Over 220 senior citizens received blood-pressure, vision, and nutrition checkups.",
    imageUrl:
      "https://commons.wikimedia.org/wiki/Special:FilePath/A_Medical_camp_organised_at_the_Public_Information_Campaign_held_in_Theni,_Tamil_Nadu_on_August_22,_2010.jpg?width=700",
    imageAlt: "Rural medical camp checkup in India",
  },
];

export function BwpLogo() {
  return (
    <svg width="38" height="38" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <rect width="40" height="40" rx="12" fill="#151E3F" />
      <circle cx="20" cy="20" r="13" stroke="#449DD1" strokeWidth="2" />
      <path
        d="M20 10C22.4 14 25 16.5 25 20.2C25 23.2 22.8 25.5 20 25.5C17.2 25.5 15 23.2 15 20.2C15 16.5 17.6 14 20 10Z"
        fill="#FF6B1A"
      />
      <path
        d="M12.5 21.5C14.8 21.2 17.2 22.5 19 25.2C16.2 26 13.4 24.4 12.5 21.5Z"
        fill="#449DD1"
      />
      <path
        d="M27.5 21.5C25.2 21.2 22.8 22.5 21 25.2C23.8 26 26.6 24.4 27.5 21.5Z"
        fill="#449DD1"
      />
    </svg>
  );
}

export function LandingPage({ onAdminLoginClick }: LandingPageProps) {
  const [slideIndex, setSlideIndex] = useState(0);
  const [aboutOpen, setAboutOpen] = useState(false);

  useEffect(() => {
    const timer = window.setInterval(() => {
      setSlideIndex((prev) => (prev + 1) % FEATURED_CAUSES.length);
    }, 3500);
    return () => window.clearInterval(timer);
  }, []);

  const activeSlide = FEATURED_CAUSES[slideIndex];

  return (
    <div className="landing-page">
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <div className="brand-header" style={{ marginBottom: 0 }}>
            <BwpLogo />
            <div>
              <strong style={{ fontSize: 17, color: "#151E3F", display: "block", lineHeight: 1.1 }}>
                Buddhist Welfare Program
              </strong>
              <small style={{ fontSize: 11, color: "#424763" }}>
                Verified Community Giving
              </small>
            </div>
          </div>

          <nav className="landing-links" aria-label="Primary">
            <a href="#transparency">Total Investments</a>
            <a href="#causes">Causes</a>
            <div className="about-dropdown-wrap">
              <button
                type="button"
                className="about-dropdown-trigger"
                aria-expanded={aboutOpen}
                onClick={() => setAboutOpen((open) => !open)}
              >
                About {aboutOpen ? "▴" : "▾"}
              </button>
              {aboutOpen && (
                <div className="about-dropdown-menu" role="menu">
                  {ABOUT_MENU_ITEMS.map((item) => (
                    <a
                      key={item.label}
                      href={item.href}
                      role="menuitem"
                      onClick={() => setAboutOpen(false)}
                    >
                      {item.label}
                    </a>
                  ))}
                </div>
              )}
            </div>
            <button type="button" className="btn" onClick={onAdminLoginClick}>
              Admin Log In
            </button>
          </nav>
        </div>
      </header>

      <main className="landing-container">
        <section className="hero-section">
          <span className="badge">KYC-Verified • Append-Only Paise Ledger</span>
          <h1 className="hero-title">
            Community Giving Built for <em>Real Accountability.</em>
          </h1>
          <p className="hero-subtitle">
            Buddhist Welfare Program (BWP) connects verified donors across India with
            high-trust community initiatives in education, healthcare, nutrition,
            entrepreneurship, farming, art &amp; culture, monasteries, and IT access.
          </p>
          <div className="row">
            <button type="button" className="btn" onClick={onAdminLoginClick}>
              Admin Log In
            </button>
            <a className="btn secondary" href="#about" style={{ textDecoration: "none" }}>
              Mission &amp; Vision
            </a>
          </div>
        </section>

        <section
          key={slideIndex}
          className="slideshow-card"
          aria-label="Featured Cause Slideshow"
        >
          <div className="slideshow-media">
            <img src={activeSlide.imageUrl} alt={activeSlide.imageAlt} />
            <span className="badge cause-card-chip">{activeSlide.category}</span>
          </div>
          <div className="slideshow-content">
            <div>
              <small className="stat-label">
                Spotlight Cause • {slideIndex + 1} / {FEATURED_CAUSES.length}
              </small>
              <h2 style={{ marginTop: 8, marginBottom: 10 }}>{activeSlide.title}</h2>
              <p style={{ margin: 0, color: "#424763", fontSize: 15 }}>{activeSlide.summary}</p>
            </div>

            <div>
              <div className="progress-track" style={{ marginBottom: 8 }}>
                <div className="progress-fill" style={{ width: `${activeSlide.progress}%` }} />
              </div>
              <div className="row" style={{ justifyContent: "space-between", fontSize: 14 }}>
                <strong>{activeSlide.raised} raised</strong>
                <span style={{ color: "#424763" }}>Goal {activeSlide.goal}</span>
              </div>

              <div className="slideshow-controls">
                <div className="slideshow-dots" role="tablist" aria-label="Cause slides">
                  {FEATURED_CAUSES.map((cause, idx) => (
                    <button
                      key={cause.title}
                      type="button"
                      className={`slideshow-dot ${idx === slideIndex ? "active" : ""}`}
                      aria-label={`Show ${cause.title}`}
                      onClick={() => setSlideIndex(idx)}
                    />
                  ))}
                </div>
                <small style={{ color: "#424763" }}>Auto-advancing showcase</small>
              </div>
            </div>
          </div>
        </section>

        <section id="transparency" className="transparency-bar" aria-label="Public Totals">
          <div className="row" style={{ alignItems: "center", justifyContent: "space-between", marginBottom: 14 }}>
            <div>
              <h2 style={{ margin: 0 }}>Public Investment &amp; Fund Transparency</h2>
              <small style={{ color: "#424763" }}>
                Aggregate totals visible to everyone — no individual donor identity is ever exposed.
              </small>
            </div>
            <span className="badge">Live Ledger Summary</span>
          </div>
          <div className="stats-grid" style={{ marginBottom: 0 }}>
            {PUBLIC_INVESTMENT_SUMMARY.map((item) => (
              <div className="stat-card" key={item.label}>
                <div className="stat-label">{item.label}</div>
                <div className="stat-value">{item.value}</div>
                <small style={{ color: "#424763" }}>{item.note}</small>
              </div>
            ))}
          </div>
        </section>

        <section id="causes" className="landing-section">
          <h2>Featured Welfare Causes</h2>
          <p style={{ color: "#424763", marginTop: 0, marginBottom: 20 }}>
            Verified community initiatives open for transparent allocation.
          </p>
          <div className="cause-cards-grid">
            {FEATURED_CAUSES.map((c) => (
              <article className="cause-card" key={c.title}>
                <div className="cause-card-media">
                  <img src={c.imageUrl} alt={c.imageAlt} loading="lazy" />
                  <span className="badge cause-card-chip">{c.category}</span>
                </div>
                <div className="cause-card-body">
                  <strong style={{ fontSize: 16 }}>{c.title}</strong>
                  <p style={{ margin: 0, fontSize: 13.5, color: "#424763" }}>{c.summary}</p>
                  <div className="progress-track" aria-label={`${c.title} funding progress`}>
                    <div className="progress-fill" style={{ width: `${c.progress}%` }} />
                  </div>
                  <div className="row" style={{ justifyContent: "space-between", fontSize: 13 }}>
                    <strong>{c.raised} raised</strong>
                    <span style={{ color: "#424763" }}>of {c.goal}</span>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section id="about" className="landing-section card">
          <div id="our-story">
            <span className="badge">Our Story</span>
            <h2 style={{ marginTop: 10 }}>About Buddhist Welfare Program (BWP)</h2>
            <p>
              BWP began with a clear commitment: underserved and rural communities across
              India deserve welfare funding that is dignified, community-led, and
              verifiable down to the last rupee. Every contribution is recorded in integer{" "}
              <strong>paise</strong> inside an append-only financial ledger, verified
              server-side via signed payment webhooks, and reconciled against approved
              utilization reports before public totals are updated.
            </p>
          </div>

          <div className="mission-vision-grid">
            <div className="mission-vision-card">
              <span className="badge">Our Mission</span>
              <h3 style={{ marginTop: 10, marginBottom: 8 }}>
                Dignified, Verifiable Support for Rural Communities
              </h3>
              <p style={{ margin: 0, fontSize: 14, color: "#424763" }}>
                Empower rural households, artisans, farmers, students, and Buddhist
                viharas through transparent micro-giving (starting from ₹1-a-day plans)
                and multi-cause allocations accessible in English, Marathi, and Hindi.
              </p>
            </div>
            <div className="mission-vision-card">
              <span className="badge">Our Vision</span>
              <h3 style={{ marginTop: 10, marginBottom: 8 }}>
                Zero-Opacity Community Welfare Infrastructure
              </h3>
              <p style={{ margin: 0, fontSize: 14, color: "#424763" }}>
                Establish a community-governed welfare standard where every rupee
                collected, utilized, and held in balance is publicly auditable without
                ever compromising donor privacy or personal KYC documents.
              </p>
            </div>
          </div>

          <div id="how-it-works">
            <h3>How Your Donation Works</h3>
            <div className="about-steps-grid">
              {HOW_IT_WORKS.map((item) => (
                <div className="about-step-card" key={item.step}>
                  <div className="about-step-num">{item.step}</div>
                  <strong style={{ display: "block", marginBottom: 4 }}>{item.title}</strong>
                  <p style={{ margin: 0, fontSize: 13.5, color: "#424763" }}>{item.detail}</p>
                </div>
              ))}
            </div>
          </div>

          <div id="blog">
            <h3>Blog &amp; Field Updates</h3>
            <div className="about-media-grid">
              {BLOG_STORIES.map((story) => (
                <article className="about-media-card" key={story.title}>
                  <img src={story.imageUrl} alt={story.imageAlt} loading="lazy" />
                  <div className="about-media-card-body">
                    <span className="badge">{story.tag}</span>
                    <strong style={{ display: "block", marginTop: 8, marginBottom: 4 }}>
                      {story.title}
                    </strong>
                    <p style={{ margin: 0, fontSize: 13.5, color: "#424763" }}>{story.summary}</p>
                  </div>
                </article>
              ))}
            </div>
          </div>

          <div className="stats-grid" style={{ marginBottom: 0 }}>
            <div id="start-fundraiser" className="stat-card">
              <div className="stat-label">Start a Fundraiser</div>
              <p style={{ margin: "8px 0 0", fontSize: 14 }}>
                Verified community organizations and viharas can submit new causes for
                Content Admin &amp; Super Admin approval with multilingual descriptions.
              </p>
            </div>
            <div id="join-us" className="stat-card">
              <div className="stat-label">Join Us</div>
              <p style={{ margin: "8px 0 0", fontSize: 14 }}>
                Become a referral-verified donor, KYC reviewer, or regional volunteer
                supporting rural outreach across Maharashtra and India.
              </p>
            </div>
            <div id="contact-us" className="stat-card">
              <div className="stat-label">Contact Us</div>
              <p style={{ margin: "8px 0 0", fontSize: 14 }}>
                Program desk: <strong>support@bwp-welfare.example.org</strong> • Grievance
                &amp; compliance reviews handled by authorized administrators.
              </p>
            </div>
          </div>
        </section>
      </main>

      <footer className="landing-footer">
        Buddhist Welfare Program (BWP) • Aggregate Public Transparency • Synthetic Development Data
      </footer>
    </div>
  );
}
