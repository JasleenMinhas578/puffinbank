import { PageHead } from "@/components/PageHead";

export default function Loading() {
  return (
    <div aria-busy="true">
      <PageHead title="Fraud review" />
      <p className="visually-hidden" role="status">Loading held transfers…</p>
      <div className="tablewrap">
        <table className="table" aria-hidden="true">
          <tbody>
            {[50, 65, 40].map((width, row) => (
              <tr key={row}>
                <td><span className="skeleton" style={{ width: `${width}%` }} /></td>
                <td><span className="skeleton" style={{ width: "70%" }} /></td>
                <td><span className="skeleton" style={{ width: "45%", marginLeft: "auto" }} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
