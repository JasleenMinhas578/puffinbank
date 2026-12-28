import { BeakLine } from "./TopBar";

// The black band at the top of every signed-in page: what this page is, in one line.
export function PageHead({ title, children }: { title: string; children?: React.ReactNode }) {
  return (
    <div className="pagehead on-black">
      <div className="pagehead__inner">
        <h1>{title}</h1>
        {children && <p>{children}</p>}
      </div>
      <BeakLine />
    </div>
  );
}
