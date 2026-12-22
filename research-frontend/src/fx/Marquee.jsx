export default function Marquee({ items }) {
  const row = items.map((item, index) => (
    <span key={item + index}>{item}<i aria-hidden="true">/</i></span>
  ));
  return (
    <div className="marquee" aria-hidden="true">
      <div className="marquee-track">{row}{row}</div>
    </div>
  );
}