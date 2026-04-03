"use client";

import { useEffect, useState } from "react";

const SEARCH_USAGE_KEY = "eka-search-usage";

function getSafeStorageCount(): number {
  if (typeof window === "undefined") {
    return 0;
  }

  const raw = window.localStorage.getItem(SEARCH_USAGE_KEY);
  const parsed = Number(raw);

  if (Number.isNaN(parsed)) {
    return 0;
  }

  return parsed;
}

export function incrementSearchUsage(): void {
  if (typeof window === "undefined") {
    return;
  }

  const next = getSafeStorageCount() + 1;
  window.localStorage.setItem(SEARCH_USAGE_KEY, String(next));
  window.dispatchEvent(new CustomEvent("eka-search-usage-updated"));
}

export function useSearchUsage(): number {
  const [usage, setUsage] = useState(0);

  useEffect(() => {
    const syncUsage = () => {
      setUsage(getSafeStorageCount());
    };

    syncUsage();
    window.addEventListener("eka-search-usage-updated", syncUsage);

    return () => {
      window.removeEventListener("eka-search-usage-updated", syncUsage);
    };
  }, []);

  return usage;
}
