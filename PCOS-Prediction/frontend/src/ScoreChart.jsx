const GROUP = 47;     // width of one score group, including the gap after it
const INNER = 40;     // width the dots can use
const TOP = 34;
const TALLEST = 230;

/** One dot is one person in the dataset, placed by the score the model gave them. */
export default function ScoreChart({ groups, threshold, score }) {
  const most = Math.max(...groups.map(g => g.pcos + g.no_pcos));
  // Put as many dots side by side as it takes to keep the tallest group on screen.
  let perRow = 5;
  while (Math.ceil(most / perRow) * (INNER / perRow) > TALLEST) perRow += 1;
  const dot = INNER / perRow;
  const width = GROUP * groups.length;
  const base = TOP + Math.ceil(most / perRow) * dot;
  const x = value => Math.min(Math.max(value, 0.005), 0.995) * width;

  return (
    <figure className="chart">
      <svg viewBox={`-4 0 ${width + 8} ${base + 44}`} role="img" aria-labelledby="chart-title">
        <title id="chart-title">
          {`People in the dataset by model score. ${groups.map(g =>
            `Score ${g.from} to ${g.to}: ${g.pcos} of ${g.pcos + g.no_pcos} have PCOS`).join(". ")}.`}
        </title>
        {groups.map((g, i) =>
          Array.from({ length: g.pcos + g.no_pcos }, (_, n) => (
            <circle
              key={`${i}-${n}`}
              className={n < g.pcos ? "dot pcos" : "dot"}
              cx={i * GROUP + 3.5 + dot * ((n % perRow) + 0.5)}
              cy={base - dot * (Math.floor(n / perRow) + 0.5)}
              r={dot * 0.37}
            />
          )))}
        <line className="axis" x1={0} x2={width} y1={base + 3} y2={base + 3} />
        <line className="cutoff" x1={x(threshold)} x2={x(threshold)} y1={TOP} y2={base + 3} />
        {[0, 50, 100].map(v => (
          <text key={v} className="tick" x={(v / 100) * width} y={base + 20}
            textAnchor={v === 0 ? "start" : v === 100 ? "end" : "middle"}>{v}</text>
        ))}
        <text className="tick" x={x(threshold)} y={base + 38} textAnchor="middle">
          cut-off {Math.round(threshold * 100)}
        </text>
        {score != null && (
          <g className="you" style={{ transform: `translateX(${x(score)}px)` }}>
            <line x1={0} x2={0} y1={22} y2={base + 3} />
            <text y={15} textAnchor={score < 0.08 ? "start" : score > 0.92 ? "end" : "middle"}>You: {Math.floor(score * 100)}</text>
          </g>
        )}
      </svg>
      <figcaption>
        <span className="key pcos">has PCOS</span>
        <span className="key">doesn&apos;t have PCOS</span>
        <span>One dot is one person in the data.</span>
      </figcaption>
    </figure>
  );
}
