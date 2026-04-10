import { useMemo, useState } from "react";
import { securityOverviewSeed } from "../utils/mockData";

export function useSecurityStatus() {
  const [overview, setOverview] = useState(securityOverviewSeed);
  const [isScanning, setIsScanning] = useState(false);
  const [scanMessage, setScanMessage] = useState<string | null>(null);

  const runSecurityScan = () => {
    setIsScanning(true);
    setScanMessage(null);
    setTimeout(() => {
      setOverview((previous) => ({ ...previous, lastScan: new Date().toISOString() }));
      setScanMessage("Data source is not connected yet. Scan results will appear after integration.");
      setIsScanning(false);
    }, 1300);
  };

  const statusNote = useMemo(() => {
    return "No live security data yet. Connect your backend to start seeing status updates.";
  }, []);

  return { overview, isScanning, runSecurityScan, statusNote, scanMessage };
}
