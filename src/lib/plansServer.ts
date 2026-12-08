import { cacheLife } from "next/cache";
import { fetchPlans, type Plan } from "./plans";

// Server-side plans for the landing page and /pricing, cached for a few minutes.
export async function getPlans(): Promise<readonly Plan[]> {
  "use cache";
  cacheLife("minutes");
  return fetchPlans();
}
