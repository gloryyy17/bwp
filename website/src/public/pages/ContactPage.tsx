import { useState, type FormEvent } from "react";
import { PageBanner } from "../components/PageBanner";
import { INTRO_MEDIA } from "../data/content";

export function ContactPage() {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [topic, setTopic] = useState("General Inquiry");
  const [message, setMessage] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !email.trim() || !message.trim()) {
      setError("Please fill in your name, email address, and message.");
      return;
    }
    setError(null);
    setSubmitted(true);
  };

  return (
    <>
      <PageBanner
        eyebrow="Contact Us"
        title="Connect With Our Team."
        subtitle="Reach out regarding community welfare programs, volunteering, institutional partnerships, or donor onboarding."
        imageUrl={INTRO_MEDIA.imageUrl}
        imageAlt={INTRO_MEDIA.imageAlt}
      />

      <section className="bwp-section bwp-section-white">
        <div className="bwp-container">
          <div className="bwp-transparency-grid">
            <div className="bwp-form-card">
              <span className="bwp-eyebrow">Send an Inquiry</span>
              <h2>Contact Form</h2>
              <p>
                Complete the form below or email us directly at{" "}
                <a href="mailto:contact@buddhistwelfareprogram.org">
                  contact@buddhistwelfareprogram.org
                </a>
                .
              </p>

              <form onSubmit={handleSubmit} noValidate>
                <div className="bwp-form-group">
                  <label htmlFor="contact-name">Full Name</label>
                  <input
                    id="contact-name"
                    type="text"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Enter your full name"
                    required
                  />
                </div>

                <div className="bwp-form-group">
                  <label htmlFor="contact-email">Email Address</label>
                  <input
                    id="contact-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.org"
                    required
                  />
                </div>

                <div className="bwp-form-group">
                  <label htmlFor="contact-topic">Topic</label>
                  <select
                    id="contact-topic"
                    value={topic}
                    onChange={(e) => setTopic(e.target.value)}
                  >
                    <option value="General Inquiry">General Inquiry</option>
                    <option value="Volunteer With Us">Volunteer With Us</option>
                    <option value="Partner With BWP">Partner With BWP</option>
                    <option value="Donor KYC & Referral Help">
                      Donor KYC &amp; Referral Help
                    </option>
                  </select>
                </div>

                <div className="bwp-form-group">
                  <label htmlFor="contact-message">Message</label>
                  <textarea
                    id="contact-message"
                    rows={5}
                    value={message}
                    onChange={(e) => setMessage(e.target.value)}
                    placeholder="How can we help?"
                    required
                  />
                </div>

                {error && (
                  <p style={{ color: "#B42318", fontWeight: 600, fontSize: "0.9rem" }}>
                    {error}
                  </p>
                )}

                <button type="submit" className="bwp-btn bwp-btn-primary">
                  Send Message
                </button>

                {submitted && (
                  <div className="bwp-success-banner" role="status">
                    <p style={{ margin: "0 0 10px", color: "#14633d" }}>
                      Thank you, {name}. Your inquiry is ready to send to our team at{" "}
                      <strong>contact@buddhistwelfareprogram.org</strong>.
                    </p>
                    <a
                      className="bwp-btn bwp-btn-primary bwp-btn-sm"
                      href={`mailto:contact@buddhistwelfareprogram.org?subject=${encodeURIComponent(
                        `[BWP Website] ${topic} - ${name}`
                      )}&body=${encodeURIComponent(
                        `Name: ${name}\nEmail: ${email}\nTopic: ${topic}\n\n${message}`
                      )}`}
                    >
                      Open in Email App
                    </a>
                  </div>
                )}
              </form>
            </div>

            <div className="bwp-panel-card">
              <span className="bwp-eyebrow">Verified Details</span>
              <h3>Organization Contact</h3>
              <div style={{ display: "flex", flexDirection: "column", gap: 14, marginTop: 18 }}>
                <div className="bwp-contact-box">
                  <strong>Official Email</strong>
                  <a href="mailto:contact@buddhistwelfareprogram.org">
                    contact@buddhistwelfareprogram.org
                  </a>
                </div>
                <div className="bwp-contact-box">
                  <strong>Service Focus</strong>
                  <span>Underserved &amp; Rural Buddhist Communities, India</span>
                </div>
                <div className="bwp-contact-box">
                  <strong>Donor Onboarding</strong>
                  <span>
                    Contributions are processed through the referral-based, KYC-verified BWP donor
                    mobile application.
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
