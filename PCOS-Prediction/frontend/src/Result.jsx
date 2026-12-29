import { FACTOR_NAMES } from './questions';

export default function Result({ result, answers, chart, headingRef }) {
  const { prediction, score, similar, factors } = result;
  const people = similar.pcos + similar.no_pcos;
  const raised = factors.filter(f => f.effect >= 0.01).slice(0, 4);

  return (
    <section className="result">
      <h2 ref={headingRef} tabIndex={-1}>
        {prediction ? "Worth talking to a doctor about" : "Not a close match with PCOS"}
      </h2>
      <p>
        You scored <strong>{Math.floor(score * 100)} out of 100</strong>.
        {people >= 20 && (
          <> Of the {people} people in the data who scored {similar.from} to {similar.to},{" "}
            <strong>{similar.pcos} had PCOS</strong>.</>
        )}
      </p>

      {chart}

      {raised.length > 0 && (
        <>
          <h3>What raised your score most</h3>
          <ul className="factors">
            {raised.map(f => (
              <li key={f.name}>
                <span>{FACTOR_NAMES[f.name]}</span>
                <span>+{Math.round(f.effect * 100)}</span>
              </li>
            ))}
          </ul>
          <p className="small">Each number is how much the score drops if only that answer is changed to a typical one.</p>
        </>
      )}

      <h3>What to do next</h3>
      {prediction ? (
        <p>
          This isn&apos;t a diagnosis. A doctor can check with your history, blood tests and sometimes a scan.
          It helps to bring the dates of your last few periods and a note of the signs you&apos;ve noticed.
        </p>
      ) : (
        <p>
          This doesn&apos;t rule PCOS out, because the model misses some real cases.
          {answers.cycle_irregular
            ? " You said your periods are irregular, and that's worth mentioning to a doctor whatever this score says."
            : " If something still worries you, it's worth asking a doctor."}
        </p>
      )}
    </section>
  );
}
