import { BWP_LOGO_SRC, CORE_PROGRAMS } from "../data/content";
import type { PublicRoute } from "../types";

interface FooterProps {
  onNavigate: (route: PublicRoute) => void;
}

export function Footer({ onNavigate }: FooterProps) {
  const handleNav = (route: PublicRoute) => {
    onNavigate(route);
  };

  return (
    <footer className="bwp-footer">
      <div className="bwp-container bwp-footer-grid">
        <div className="bwp-footer-brand-col">
          <div className="bwp-footer-logo-frame">
            <img
              src={BWP_LOGO_SRC}
              alt="Buddhist Welfare Program Official Logo"
              className="bwp-footer-logo"
            />
          </div>
          <p className="bwp-footer-desc">
            Buddhist Welfare Program (BWP) is a referral-based, KYC-verified community welfare
            initiative supporting education, healthcare, cultural preservation, and sustainable
            rural development across India.
          </p>
          <a
            href="/donate"
            className="bwp-btn bwp-btn-white"
            onClick={(e) => {
              e.preventDefault();
              handleNav("/donate");
            }}
          >
            Support Our Mission
          </a>
        </div>

        <div>
          <h4 className="bwp-footer-heading">Quick Links</h4>
          <ul className="bwp-footer-list">
            <li>
              <a href="/" onClick={(e) => { e.preventDefault(); handleNav("/"); }}>
                Home
              </a>
            </li>
            <li>
              <a href="/about" onClick={(e) => { e.preventDefault(); handleNav("/about"); }}>
                About Us
              </a>
            </li>
            <li>
              <a href="/impact" onClick={(e) => { e.preventDefault(); handleNav("/impact"); }}>
                Our Impact
              </a>
            </li>
            <li>
              <a href="/transparency" onClick={(e) => { e.preventDefault(); handleNav("/transparency"); }}>
                Fund Transparency
              </a>
            </li>
            <li>
              <a href="/gallery" onClick={(e) => { e.preventDefault(); handleNav("/gallery"); }}>
                Gallery
              </a>
            </li>
            <li>
              <a href="/contact" onClick={(e) => { e.preventDefault(); handleNav("/contact"); }}>
                Contact Us
              </a>
            </li>
          </ul>
        </div>

        <div>
          <h4 className="bwp-footer-heading">Our Programs</h4>
          <ul className="bwp-footer-list">
            {CORE_PROGRAMS.slice(0, 6).map((prog) => (
              <li key={prog.slug}>
                <a
                  href="/programs"
                  onClick={(e) => {
                    e.preventDefault();
                    handleNav("/programs");
                  }}
                >
                  {prog.title}
                </a>
              </li>
            ))}
          </ul>
        </div>

        <div>
          <h4 className="bwp-footer-heading">Connect &amp; Governance</h4>
          <ul className="bwp-footer-list">
            <li>
              <a href="mailto:contact@buddhistwelfareprogram.org">
                contact@buddhistwelfareprogram.org
              </a>
            </li>
            <li>India — Community &amp; Rural Outreach</li>
            <li>
              <a
                href="/transparency"
                onClick={(e) => {
                  e.preventDefault();
                  handleNav("/transparency");
                }}
              >
                Public Utilization Reports
              </a>
            </li>
          </ul>

          <div className="bwp-footer-social" aria-label="Social Channels">
            <a
              href="/contact"
              onClick={(e) => {
                e.preventDefault();
                handleNav("/contact");
              }}
            >
              Community Updates
            </a>
          </div>
        </div>
      </div>

      <div className="bwp-footer-bottom">
        <div className="bwp-container bwp-footer-bottom-inner">
          <span>
            &copy; {new Date().getFullYear()} Buddhist Welfare Program (BWP). All rights reserved.
          </span>
          <span>Compassion &bull; Community &bull; Welfare</span>
        </div>
      </div>
    </footer>
  );
}
