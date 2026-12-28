import { useState } from "react";
import { BWP_LOGO_SRC } from "../data/content";
import type { PublicRoute } from "../types";

interface NavbarProps {
  currentRoute: PublicRoute;
  onNavigate: (route: PublicRoute) => void;
}

const NAV_ITEMS: { label: string; route: PublicRoute }[] = [
  { label: "Home", route: "/" },
  { label: "About Us", route: "/about" },
  { label: "Our Sectors", route: "/programs" },
  { label: "Our Impact", route: "/impact" },
  { label: "Fund Transparency", route: "/transparency" },
  { label: "Gallery", route: "/gallery" },
  { label: "Contact", route: "/contact" },
];

export function Navbar({ currentRoute, onNavigate }: NavbarProps) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const handleNav = (route: PublicRoute) => {
    setMobileOpen(false);
    onNavigate(route);
  };

  return (
    <header className="bwp-navbar-wrap">
      <div className="bwp-container">
        <div className="bwp-navbar-pill">
          <a
            href="/"
            className="bwp-brand-link"
            onClick={(e) => {
              e.preventDefault();
              handleNav("/");
            }}
            aria-label="Buddhist Welfare Program Home"
          >
            <img
              src={BWP_LOGO_SRC}
              alt="Buddhist Welfare Program Official Logo"
              className="bwp-brand-logo"
            />
          </a>

          <nav className="bwp-nav-desktop" aria-label="Primary Navigation">
            {NAV_ITEMS.map((item) => (
              <a
                key={item.route}
                href={item.route}
                className={`bwp-nav-link ${currentRoute === item.route ? "active" : ""}`}
                onClick={(e) => {
                  e.preventDefault();
                  handleNav(item.route);
                }}
              >
                {item.label}
              </a>
            ))}
          </nav>

          <div className="bwp-nav-actions">
            <a
              href="https://bwp-admin-web.onrender.com/"
              className="bwp-nav-login"
              target="_blank"
              rel="noopener noreferrer"
            >
              Admin Login
            </a>
            <a
              href="/donate"
              className="bwp-btn bwp-btn-primary bwp-donate-cta"
              onClick={(e) => {
                e.preventDefault();
                handleNav("/donate");
              }}
            >
              Donate Now
            </a>

            <button
              type="button"
              className="bwp-mobile-toggle"
              aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
              aria-expanded={mobileOpen}
              onClick={() => setMobileOpen((prev) => !prev)}
            >
              <span className="bwp-hamburger-bar" />
              <span className="bwp-hamburger-bar" />
              <span className="bwp-hamburger-bar" />
            </button>
          </div>
        </div>
      </div>

      {mobileOpen && (
        <nav className="bwp-nav-mobile" aria-label="Mobile Navigation">
          <div className="bwp-container bwp-nav-mobile-inner">
            {NAV_ITEMS.map((item) => (
              <a
                key={item.route}
                href={item.route}
                className={`bwp-mobile-link ${currentRoute === item.route ? "active" : ""}`}
                onClick={(e) => {
                  e.preventDefault();
                  handleNav(item.route);
                }}
              >
                {item.label}
              </a>
            ))}
            <a
              href="https://bwp-admin-web.onrender.com/"
              className="bwp-mobile-link"
              target="_blank"
              rel="noopener noreferrer"
            >
              Admin Login
            </a>
            <a
              href="/donate"
              className="bwp-btn bwp-btn-primary bwp-mobile-donate"
              onClick={(e) => {
                e.preventDefault();
                handleNav("/donate");
              }}
            >
              Donate Now
            </a>
          </div>
        </nav>
      )}
    </header>
  );
}
