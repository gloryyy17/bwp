import { useCallback, useEffect, useState } from "react";
import { apiClient } from "../api/client";
import type { CauseItem, TransparencySummary } from "../types";
import { Footer } from "./components/Footer";
import { Lightbox } from "./components/Lightbox";
import { Navbar } from "./components/Navbar";
import { GALLERY_PHOTOS } from "./data/content";
import { useScrollReveal } from "./hooks/useScrollReveal";
import { AboutPage } from "./pages/AboutPage";
import { ContactPage } from "./pages/ContactPage";
import { DonatePage } from "./pages/DonatePage";
import { GalleryPage } from "./pages/GalleryPage";
import { HomePage } from "./pages/HomePage";
import { ImpactPage } from "./pages/ImpactPage";
import { ProgramsPage } from "./pages/ProgramsPage";
import { TransparencyPage } from "./pages/TransparencyPage";
import "./public.css";
import type { GalleryPhoto, PublicRoute } from "./types";

interface PublicWebsiteProps {
  onAdminLoginClick?: () => void;
}

const VALID_ROUTES = new Set<PublicRoute>([
  "/",
  "/about",
  "/programs",
  "/impact",
  "/transparency",
  "/gallery",
  "/contact",
  "/donate",
]);

function resolveRoute(pathname: string): PublicRoute {
  const cleaned = pathname.replace(/\/+$/, "") || "/";
  return VALID_ROUTES.has(cleaned as PublicRoute) ? (cleaned as PublicRoute) : "/";
}

export function PublicWebsite(_props: PublicWebsiteProps) {
  const [route, setRoute] = useState<PublicRoute>(() =>
    resolveRoute(typeof window !== "undefined" ? window.location.pathname : "/")
  );
  const [causes, setCauses] = useState<CauseItem[]>([]);
  const [summary, setSummary] = useState<TransparencySummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [lastSyncedAt, setLastSyncedAt] = useState<string | null>(null);

  const [lightboxPhotos, setLightboxPhotos] = useState<GalleryPhoto[]>(GALLERY_PHOTOS);
  const [lightboxIndex, setLightboxIndex] = useState<number | null>(null);

  useScrollReveal(route);

  const navigate = useCallback((nextRoute: PublicRoute) => {
    setRoute(nextRoute);
    if (typeof window !== "undefined") {
      if (window.location.pathname !== nextRoute) {
        window.history.pushState({}, "", nextRoute);
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }, []);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const onPopState = () => {
      setRoute(resolveRoute(window.location.pathname));
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const loadLivePublicData = useCallback(async () => {
    try {
      const [liveCauses, liveSummary] = await Promise.all([
        apiClient.listPublicCauses("en"),
        apiClient.getTransparencySummary(),
      ]);
      setCauses(liveCauses.filter((c) => c.status === "ACTIVE"));
      setSummary(liveSummary);
      setLastSyncedAt(new Date().toLocaleTimeString());
    } catch {
      // Offline or test environments keep clean placeholder state until backend connects.
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadLivePublicData();
    const timer = window.setInterval(() => {
      void loadLivePublicData();
    }, 15000);
    return () => window.clearInterval(timer);
  }, [loadLivePublicData]);

  const handleOpenLightbox = useCallback(
    (index: number, photosList?: GalleryPhoto[]) => {
      setLightboxPhotos(photosList ?? GALLERY_PHOTOS);
      setLightboxIndex(index);
    },
    []
  );

  return (
    <div className="bwp-public">
      <Navbar currentRoute={route} onNavigate={navigate} />

      <main>
        {route === "/" && (
          <HomePage
            causes={causes}
            summary={summary}
            loading={loading}
            onNavigate={navigate}
            onOpenLightbox={(idx) => handleOpenLightbox(idx, GALLERY_PHOTOS)}
          />
        )}
        {route === "/about" && <AboutPage onNavigate={navigate} />}
        {route === "/programs" && (
          <ProgramsPage causes={causes} loading={loading} onNavigate={navigate} />
        )}
        {route === "/impact" && (
          <ImpactPage
            causes={causes}
            summary={summary}
            loading={loading}
            onNavigate={navigate}
          />
        )}
        {route === "/transparency" && (
          <TransparencyPage
            summary={summary}
            loading={loading}
            lastSyncedAt={lastSyncedAt}
            onRefresh={() => void loadLivePublicData()}
            onNavigate={navigate}
          />
        )}
        {route === "/gallery" && (
          <GalleryPage onOpenLightbox={handleOpenLightbox} />
        )}
        {route === "/contact" && <ContactPage />}
        {route === "/donate" && (
          <DonatePage causes={causes} loading={loading} onNavigate={navigate} />
        )}
      </main>

      <Footer onNavigate={navigate} />

      <Lightbox
        photos={lightboxPhotos}
        activeIndex={lightboxIndex}
        onClose={() => setLightboxIndex(null)}
        onChangeIndex={setLightboxIndex}
      />
    </div>
  );
}
