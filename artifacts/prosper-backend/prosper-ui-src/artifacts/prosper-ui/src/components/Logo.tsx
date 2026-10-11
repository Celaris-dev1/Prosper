/**
 * Prosper mark: a cube made of blocks, an orbit around it and a pointer (build it, then play it). Flat shapes on black so it stays clear at 16px.
 * The same artwork is public/favicon.svg and assets/brand/prosper.svg, and is inlined in the setup page.
 */
export function LogoMark({ size = 32, className }: { size?: number; className?: string }) {
  return (
    <svg width={size} height={size} viewBox="243 256 780 780" className={className} role="img" aria-label="Prosper">
      <rect x="243" y="256" width="780" height="780" rx="170" fill="#000" />
      <g fill="#fff">
        <path d="M635 344 781 428 635 513 490 428Z" />
        <path d="M484 460 618 537V670L484 584Z" />
        <path d="M364 560 487 632V798L364 727Z" />
      </g>
      <g fill="#a19bfd">
        <path d="M647 537 781 463V584L647 667Z" />
        <path d="M779 625 897 553V718L779 790Z" />
        <path d="M632 692 745 759V802L701 875 632 910 520 847V760Z" />
        <circle cx="428" cy="398" r="30" />
        <circle cx="906" cy="771" r="27" />
      </g>
      <g fill="none" stroke="#a19bfd" strokeWidth="11">
        <path d="M388 420C310 490 270 570 300 650 312 678 328 697 345 708" />
        <path d="M466 378C500 360 540 350 585 347" />
        <path d="M824 452C930 495 985 560 986 630 987 670 965 710 935 740" />
        <path d="M866 790C840 805 810 818 780 824" />
      </g>
      <path d="M678 772 837 871 775 896 743 947 706 806Z" fill="#a19bfd" stroke="#000" strokeWidth="10" strokeLinejoin="round" />
    </svg>
  );
}

export function Logo({ size = 28, className = "" }: { size?: number; className?: string }) {
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <LogoMark size={size} />
      <span className="text-[17px] font-semibold tracking-tight text-foreground">Prosper</span>
    </span>
  );
}
