import { ImageResponse } from "next/og";

// The picture shown when the site's link is pasted into LinkedIn, Slack or a message.
export const alt = "PuffinBank: a simulated bank with an AI assistant";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

const BANDS = [
  { name: "Assistant", color: "#f2542d" },
  { name: "Policy answers", color: "#f6b93b" },
  { name: "Fraud check", color: "#8fb1c9" },
];

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "space-between", background: "#111315", color: "#ffffff", padding: 72 }}>
        <div style={{ display: "flex", alignItems: "center", fontSize: 40, fontWeight: 700 }}>
          <svg width="56" height="48" viewBox="0 0 42 36" style={{ marginRight: 20 }}>
            <polygon points="0,0 42,18 0,18" fill="#f2542d" />
            <polygon points="0,18 42,18 16.3,29 0,29" fill="#f6b93b" />
            <polygon points="0,29 16.3,29 0,36" fill="#8fb1c9" />
          </svg>
          PuffinBank
        </div>
        <div style={{ display: "flex", flexDirection: "column" }}>
          <div style={{ fontSize: 68, lineHeight: 1.1, letterSpacing: -1 }}>A simulated bank with an AI assistant.</div>
          <div style={{ fontSize: 30, color: "#c5cbd1", marginTop: 24 }}>It does real banking tasks. Code decides what it is allowed to do.</div>
        </div>
        <div style={{ display: "flex" }}>
          {BANDS.map((band) => (
            <div key={band.name} style={{ display: "flex", background: band.color, color: "#111315", fontSize: 28, padding: "12px 30px", borderRadius: 999, marginRight: 16 }}>{band.name}</div>
          ))}
        </div>
      </div>
    ),
    size,
  );
}
