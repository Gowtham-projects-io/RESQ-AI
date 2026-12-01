import React from "react";

/**
 * Shared responsive grid:
 * - Mobile (<768px): 1 column
 * - Tablet (768px-1024px): 2 columns
 * - Desktop (>1024px): 2, 3, or 4 columns via `cols`
 */
export function ResponsiveGrid({ children, cols = 4, className = "" }) {
  const desktopCols =
    cols === 2 ? "lg:grid-cols-2" : cols === 3 ? "lg:grid-cols-3" : "lg:grid-cols-4";
  return (
    <div className={`grid grid-cols-1 md:grid-cols-2 ${desktopCols} gap-4 ${className}`}>
      {children}
    </div>
  );
}

export function ResponsiveTable({ children }) {
  return (
    <div className="w-full overflow-x-auto rounded-2xl border border-[#DFE6E2] bg-[#FFFFFF] shadow-sm">
      {children}
    </div>
  );
}
