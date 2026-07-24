/**
 * Configuration for the mobile application.
 * Replace BASE_URL with your machine's local IP address (e.g., http://192.168.1.5:8000)
 * Do NOT use localhost or 127.0.0.1 if testing on a physical device or emulator.
 */

export const CONFIG = {
  // Point this to your FastAPI backend
  BASE_URL: "http://192.168.1.100:8000",
  
  // Theme settings matching the web dashboard (slate, amber, red)
  theme: {
    colors: {
      background: "#020617",
      surface: "#0f172a",
      surfaceHover: "#1e293b",
      border: "#334155",
      text: "#f8fafc",
      textMuted: "#94a3b8",
      primary: "#475569",
      accentGreen: "#10b981",
      accentAmber: "#f59e0b",
      accentRed: "#ef4444",
    }
  }
};
