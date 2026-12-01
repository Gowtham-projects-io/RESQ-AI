import { useEffect, useState } from "react";

export function useResponsive() {
  const getLayout = () => {
    const w = typeof window !== "undefined" ? window.innerWidth : 1280;
    return {
      width: w,
      isMobile: w < 768,
      isTablet: w >= 768 && w <= 1024,
      isDesktop: w > 1024,
    };
  };

  const [state, setState] = useState(getLayout);

  useEffect(() => {
    const onResize = () => setState(getLayout());
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  return state;
}
