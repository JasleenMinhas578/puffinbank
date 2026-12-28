// Shown while the server fetches balances and history: rows in the shape of what is coming.
export default function Loading() {
  return (
    <div className="split" aria-busy="true">
      <div>
        <h1>Your accounts</h1>
        <p className="visually-hidden" role="status">Loading your accounts and history…</p>
        <div className="tablewrap" style={{ marginTop: "var(--space-4)" }}>
          <table className="table" aria-hidden="true">
            <tbody>
              {[40, 55, 35, 60, 45, 50].map((width, row) => (
                <tr key={row}>
                  <td><span className="skeleton" style={{ width: `${width}%` }} /></td>
                  <td><span className="skeleton" style={{ width: "60%" }} /></td>
                  <td><span className="skeleton" style={{ width: "70%", marginLeft: "auto" }} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
      <div className="panel" aria-hidden="true">
        <h2>Send money</h2>
        <span className="skeleton" style={{ height: "var(--control-height)" }} />
      </div>
    </div>
  );
}
