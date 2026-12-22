import { useQuery } from "@tanstack/react-query";

import { api } from "@/shared/api/client";
import type { SiteContent } from "@/shared/api/types";

export function useSite() {
  return useQuery({ queryKey: ["site"], queryFn: () => api<SiteContent>("/api/site/"), staleTime: Infinity });
}
