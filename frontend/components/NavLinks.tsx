"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// A client component only because it needs the current URL to mark the active link.
export function NavLinks({ links }: { links: { href: string; label: string }[] }) {
  const pathname = usePathname();
  return (
    <nav aria-label="Main">
      <ul className="nav">
        {links.map((link) => (
          <li key={link.href}>
            <Link href={link.href} aria-current={pathname === link.href ? "page" : undefined}>{link.label}</Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
