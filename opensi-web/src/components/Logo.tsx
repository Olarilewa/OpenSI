export default function Logo() {
  return (
    <span className="flex items-center gap-2.5">
      <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden="true"><rect width="26" height="26" rx="3" fill="#0E0E0D" />
        <g stroke="#C9B8A6" strokeWidth="1.4"><line x1="5" x2="21" y1="9" y2="9" /><line x1="8" x2="18" y1="17" y2="17" /></g>
        <circle cx="13" cy="9" r="2.2" fill="#F4F0E8" /><circle cx="13" cy="17" r="2.2" fill="#F4F0E8" /></svg>
      <span className="font-serif text-lg font-semibold leading-none">OpenSI<span className="ml-2 hidden font-sans text-xs font-normal text-mist sm:inline">Open Safety Intelligence</span></span>
    </span>
  );
}
