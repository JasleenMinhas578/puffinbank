import Link from "next/link";

/** Previous and next links for a list split into pages. `href` builds the link for a page number. */
export function Pages({ page, pages, href, label }: { page: number; pages: number; href: (page: number) => string; label: string }) {
  if (pages <= 1) return null;
  return (
    <nav className="pages" aria-label={label}>
      {page > 1 ? <Link href={href(page - 1)} className="button button--quiet button--small">Previous</Link> : <span className="button button--quiet button--small" aria-disabled="true">Previous</span>}
      <span>Page {page} of {pages}</span>
      {page < pages ? <Link href={href(page + 1)} className="button button--quiet button--small">Next</Link> : <span className="button button--quiet button--small" aria-disabled="true">Next</span>}
    </nav>
  );
}

/** Which slice of a list a page number shows. Bad or missing page numbers become page 1. */
export function paginate<T>(items: T[], requested: string | undefined, size: number) {
  const pages = Math.max(1, Math.ceil(items.length / size));
  const page = Math.min(pages, Math.max(1, Number.parseInt(requested ?? "1", 10) || 1));
  return { page, pages, shown: items.slice((page - 1) * size, page * size) };
}
