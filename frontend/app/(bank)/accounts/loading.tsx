import { PageHead } from "@/components/PageHead";

// Shown while balances and history load: the page's shape, so nothing jumps.
export default function Loading() {
  return (
    <>
      <PageHead title="Your accounts" />
      <div className="tablewrap" aria-busy="true">
        <p className="empty"><span className="skeleton" /><span className="visually-hidden">Loading your accounts</span></p>
      </div>
    </>
  );
}
