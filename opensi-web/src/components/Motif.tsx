/* Confidence-interval motif: the platform's visual identity is measurement with uncertainty. Decorative; illustrative values only. */
const rows = [[40, 120, 205], [30, 95, 150], [70, 160, 250], [55, 110, 170], [20, 140, 230], [85, 175, 260]];
export default function Motif({ className = "" }: { className?: string }) {
  return (
    <svg viewBox="0 0 300 220" className={className} role="img" aria-label="Decorative chart of estimates with uncertainty ranges">
      {rows.map(([lo, mid, hi], i) => (
        <g key={i} stroke="#C9B8A6" strokeWidth="1.5">
          <line x1="10" x2="290" y1={20 + i * 34} y2={20 + i * 34} stroke="#2A2927" strokeWidth="1" />
          <line x1={lo} x2={hi} y1={20 + i * 34} y2={20 + i * 34} />
          <line x1={lo} x2={lo} y1={14 + i * 34} y2={26 + i * 34} />
          <line x1={hi} x2={hi} y1={14 + i * 34} y2={26 + i * 34} />
          <circle cx={mid} cy={20 + i * 34} r="4.5" fill="#F4F0E8" stroke="none" />
        </g>
      ))}
    </svg>
  );
}
