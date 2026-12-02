import { useEffect, useRef, useState } from "react";

const MAX_RETRIES = 2;

function ProductImageInner({
  src,
  alt,
  eager = true,
  highPriority = false,
  fallbackText = "PERFUME",
  fallbackClassName = "no-image",
  className = "",
}) {
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);
  const [retryCount, setRetryCount] = useState(0);
  const retryTimerRef = useRef(null);
  const imgRef = useRef(null);

  useEffect(() => {
    const rafId = requestAnimationFrame(() => {
      const img = imgRef.current;
      if (img && img.complete && img.naturalWidth > 0) {
        setLoaded(true);
      }
    });
    return () => {
      cancelAnimationFrame(rafId);
      if (retryTimerRef.current) {
        clearTimeout(retryTimerRef.current);
      }
    };
  }, []);

  if (!src || failed) {
    return <div className={fallbackClassName}>{fallbackText}</div>;
  }

  const effectiveSrc =
    retryCount === 0
      ? src
      : `${src}${src.includes("?") ? "&" : "?"}retry=${retryCount}`;

  const handleLoad = () => {
    setLoaded(true);
    setFailed(false);
  };

  const handleError = () => {
    if (retryCount < MAX_RETRIES) {
      const nextRetry = retryCount + 1;
      retryTimerRef.current = setTimeout(() => {
        setRetryCount(nextRetry);
      }, 700 * nextRetry);
      return;
    }
    setFailed(true);
  };

  return (
    <>
      {!loaded && <div className="product-image-shimmer" aria-hidden="true" />}
      <img
        ref={imgRef}
        src={effectiveSrc}
        alt={alt}
        className={className}
        loading={eager ? "eager" : "lazy"}
        decoding="async"
        fetchPriority={highPriority ? "high" : "auto"}
        onLoad={handleLoad}
        onError={handleError}
      />
    </>
  );
}

export default function ProductImage(props) {
  return <ProductImageInner key={props.src || "empty"} {...props} />;
}

