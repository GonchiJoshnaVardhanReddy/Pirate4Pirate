import { useState } from "react";
import { ThreatEntry, threatFeedSeed } from "../utils/mockData";

export function useThreatFeed() {
  const [threats] = useState<ThreatEntry[]>(threatFeedSeed);

  return { threats };
}
