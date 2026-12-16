"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// Pages are added here when they exist. Work and QA follow in a later step.
const LINKS = [
  { href: "/", label: "Overview" },
  { href: "/people", label: "People" },
] as const;

export function MainNav() {
  const pathname = usePathname();

  return (
    <nav className="main-nav" aria-label="Main">
      {LINKS.map((link) => {
        const isCurrent = link.href === "/" ? pathname === "/" : pathname.startsWith(link.href);
        return (
          <Link
            key={link.href}
            href={link.href}
            className="main-nav__link"
            aria-current={isCurrent ? "page" : undefined}
          >
            {link.label}
          </Link>
        );
      })}
    </nav>
  );
}