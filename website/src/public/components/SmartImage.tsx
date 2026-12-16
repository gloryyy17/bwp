import { useState, type ImgHTMLAttributes } from "react";

interface SmartImageProps extends ImgHTMLAttributes<HTMLImageElement> {
  fallbackLabel?: string;
  fallbackSrc?: string;
}

export function SmartImage({
  src,
  alt,
  className = "",
  fallbackLabel,
  fallbackSrc,
  loading = "lazy",
  ...rest
}: SmartImageProps) {
  const [stage, setStage] = useState<"primary" | "fallback" | "text">("primary");

  const activeSrc = stage === "primary" ? src : stage === "fallback" ? fallbackSrc : undefined;

  if (stage === "text" || !activeSrc) {
    return (
      <div
        className={`bwp-img-fallback ${className}`}
        role="img"
        aria-label={alt || fallbackLabel || "BWP community photograph"}
      >
        <span>{fallbackLabel || alt || "Buddhist Welfare Program"}</span>
      </div>
    );
  }

  return (
    <img
      src={activeSrc}
      alt={alt}
      loading={loading}
      decoding="async"
      className={className}
      onError={() => {
        if (stage === "primary" && fallbackSrc && fallbackSrc !== src) {
          setStage("fallback");
        } else {
          setStage("text");
        }
      }}
      {...rest}
    />
  );
}
