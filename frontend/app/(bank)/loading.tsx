// Shown while any signed-in page fetches its data, so the screen never looks frozen.
export default function Loading() {
  return (
    <div className="tablewrap" aria-busy="true">
      <p className="empty"><span className="skeleton" /><span className="visually-hidden">Loading</span></p>
    </div>
  );
}
