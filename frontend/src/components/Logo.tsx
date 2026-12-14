export function Logo({ size = 32 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true">
      <rect x="2" y="2" width="60" height="60" rx="16" className="fill-navy-900 stroke-navy-600" />
      <ellipse
        cx="32"
        cy="32"
        rx="20"
        ry="8"
        fill="none"
        className="stroke-turquoise-400"
        strokeWidth="3"
        transform="rotate(-30 32 32)"
      />
      <path
        d="M22 42 L22 22 L32 34 L42 22 L42 42"
        fill="none"
        className="stroke-frost-50"
        strokeWidth="5"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}
