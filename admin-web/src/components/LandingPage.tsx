interface LandingPageProps {
  onAdminLoginClick: () => void;
}

const publicWebsiteUrl = "https://website-chi-three-m0z0a571eh.vercel.app/";

export function LandingPage({ onAdminLoginClick }: LandingPageProps) {
  return (
    <>
      <main className="public-website-shell">
        <iframe
          className="public-website-frame"
          src={publicWebsiteUrl}
          title="Buddhist Welfare Program official website"
        />
      </main>
      <button
        type="button"
        className="btn public-website-admin-login"
        onClick={onAdminLoginClick}
      >
        Admin Log In
      </button>
    </>
  );
}
