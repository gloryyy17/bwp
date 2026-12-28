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
      <div className="bwp-container">
        <div className="bwp-footer-grid">
          <div className="bwp-footer-brand-col">
            <img
              src={BWP_LOGO_SRC}
              alt="Buddhist Welfare Program Official Logo"
              className="bwp-footer-logo"
            />
            <p className="bwp-footer-desc">
              Connecting donors, organizations, and communities to build resilient education,
              healthcare, technology, enterprise, agriculture, and cultural heritage.
            </p>
            <div className="bwp-footer-social-pills">
              <a
                href="/"
                className="bwp-icon-pill"
                aria-label="BWP Home"
                onClick={(e) => {
                  e.preventDefault();
                  handleNav("/");
                }}
              >
                &#127760;
              </a>
              <a
                href="mailto:contact@buddhistwelfareprogram.org"
                className="bwp-icon-pill"
                aria-label="Email BWP"
              >
                &#9993;
              </a>
              <a
                href="/gallery"
                className="bwp-icon-pill"
                aria-label="BWP Community Gallery"
                onClick={(e) => {
                  e.preventDefault();
                  handleNav("/gallery");
                }}
              >
                &#128247;
              </a>
            </div>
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
                <a href="/donate" onClick={(e) => { e.preventDefault(); handleNav("/donate"); }}>
                  Donate Now
                </a>
              </li>
              <li>
                <a
                  href="/transparency"
                  onClick={(e) => {
                    e.preventDefault();
                    handleNav("/transparency");
                  }}
                >
                  Fund Transparency
                </a>
              </li>
              <li>
                <a
                  href="https://bwp-admin-web.onrender.com/"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Admin Dashboard Login
                </a>
              </li>
            </ul>
          </div>

          <div>
            <h4 className="bwp-footer-heading">Development Sectors</h4>
            <ul className="bwp-footer-list">
              {CORE_PROGRAMS.map((prog) => (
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
            <h4 className="bwp-footer-heading">Contact &amp; Community</h4>
            <ul className="bwp-footer-list">
              <li>
                <a href="mailto:contact@buddhistwelfareprogram.org">
                  contact@buddhistwelfareprogram.org
                </a>
              </li>
              <li>India — Community &amp; Rural Outreach</li>
              <li>
                <a href="/gallery" onClick={(e) => { e.preventDefault(); handleNav("/gallery"); }}>
                  Photo Gallery
                </a>
              </li>
              <li>
                <a href="/contact" onClick={(e) => { e.preventDefault(); handleNav("/contact"); }}>
                  Contact Us
                </a>
              </li>
            </ul>
          </div>
        </div>

        <div className="bwp-footer-bottom">
          <span>
            &copy; {new Date().getFullYear()} Buddhist Welfare Program (BWP). All rights reserved.
          </span>
          <span>Compassion &bull; Community &bull; Welfare</span>
        </div>
      </div>
    </footer>
  );
}
