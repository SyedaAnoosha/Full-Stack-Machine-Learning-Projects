import { useEffect, useRef, useState } from 'react';
import axios from 'axios';
import Result from './Result';
import ScoreChart from './ScoreChart';
import { EMPTY, PLACES, bmiFrom, readForm } from './questions';

const API_URL = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

function NumberField({ name, label, unit, hint, value, error, onChange }) {
  const described = [hint && `${name}-hint`, error && `${name}-error`].filter(Boolean).join(" ") || undefined;
  return (
    <div className="field">
      <label htmlFor={name}>{label}</label>
      {hint && <p className="hint" id={`${name}-hint`}>{hint}</p>}
      <span className="with-unit">
        <input
          id={name} name={name} type="number" inputMode="decimal" step="any" value={value} onChange={onChange}
          aria-invalid={Boolean(error)} aria-describedby={described}
        />
        {unit && <span>{unit}</span>}
      </span>
      {error && <p className="field-error" id={`${name}-error`}>{error}</p>}
    </div>
  );
}

function YesNo({ name, label, hint, value, error, onChange }) {
  const described = [hint && `${name}-hint`, error && `${name}-error`].filter(Boolean).join(" ") || undefined;
  return (
    <fieldset className="yes-no" aria-describedby={described}>
      <legend>{label}</legend>
      <div className="options">
        {[["1", "Yes"], ["0", "No"]].map(([option, text], i) => (
          <label key={option}>
            <input
              id={i === 0 ? name : undefined} type="radio" name={name} value={option}
              checked={value === option} onChange={onChange}
            />
            <span>{text}</span>
          </label>
        ))}
      </div>
      {hint && <p className="hint" id={`${name}-hint`}>{hint}</p>}
      {error && <p className="field-error" id={`${name}-error`}>{error}</p>}
    </fieldset>
  );
}

function App() {
  const [form, setForm] = useState(EMPTY);
  const [place, setPlace] = useState("pakistan");
  const [scanTicked, setScanTicked] = useState(false);
  const [errors, setErrors] = useState({});
  const [models, setModels] = useState(null);
  const [result, setResult] = useState(null);
  const [problem, setProblem] = useState("");
  const [loading, setLoading] = useState(false);
  const heading = useRef(null);

  const withScan = place === "india" && scanTicked;
  const { path, numbers, groups } = PLACES[place];

  useEffect(() => {
    axios.get(`${API_URL}/model`).then(res => setModels(res.data)).catch(() => setModels(null));
  }, []);

  useEffect(() => {
    if (result) heading.current?.focus();
  }, [result]);

  const handleChange = ({ target: { name, value } }) => {
    setForm(prev => ({ ...prev, [name]: value }));
    setErrors(prev => ({ ...prev, [name]: undefined }));
    setResult(null); // an old result no longer matches the answers
  };

  const changePlace = ({ target }) => {
    setPlace(target.value);
    setErrors({});
    setProblem("");
    setResult(null);
  };

  const toggleScan = ({ target }) => {
    setScanTicked(target.checked);
    setResult(null);
  };

  const startAgain = () => {
    setForm(EMPTY);
    setScanTicked(false);
    setErrors({});
    setResult(null);
    setProblem("");
    document.getElementById(numbers[0])?.focus();
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setProblem("");
    const { errors: found, payload } = readForm(form, place, withScan);
    setErrors(found);
    if (!payload) {
      const first = [...e.target.elements].find(el => found[el.name]);
      first?.focus();
      return;
    }
    setLoading(true);
    try {
      const [{ data }, info] = await Promise.all([
        axios.post(`${API_URL}${path}`, payload),
        models ?? axios.get(`${API_URL}/model`).then(res => res.data),
      ]);
      setModels(info);
      setResult({ ...data, answers: payload });
    } catch (err) {
      setProblem(err.response?.status === 422
        ? "The model can't use one of these answers. Check the numbers and try again."
        : "The prediction service isn't answering. Check that the API is running, then try again.");
    } finally {
      setLoading(false);
    }
  };

  const model = models?.[place === "pakistan" ? "pakistan" : withScan ? "scan" : "answers"];
  const bmi = bmiFrom(form.height, form.weight);
  const chart = model && <ScoreChart groups={model.groups} threshold={model.threshold} score={result?.score} />;
  const field = name => ({ name, value: form[name], error: errors[name], onChange: handleChange });

  return (
    <>
      <header>
        <h1>How closely do your answers match PCOS?</h1>
        <p>
          Answer a few questions and see where you land among real people from a public dataset.
          This is a personal machine learning project. It can&apos;t diagnose PCOS or rule it out.
        </p>
      </header>

      <main>
        <form onSubmit={handleSubmit} noValidate>
          <fieldset className="places">
            <legend>Who should we compare you with?</legend>
            {Object.entries(PLACES).map(([key, { label, note }]) => (
              <label key={key}>
                <input type="radio" name="place" value={key} checked={place === key} onChange={changePlace} />
                <span><strong>{label}</strong>{note}</span>
              </label>
            ))}
          </fieldset>

          <section>
            <h2>About you</h2>
            <div className="numbers">
              {numbers.includes("age") && <NumberField label="Age" unit="years" {...field("age")} />}
              {numbers.includes("height") && <NumberField label="Height" unit="cm" {...field("height")} />}
              {numbers.includes("weight") && <NumberField label="Weight" unit="kg" {...field("weight")} />}
            </div>
            {numbers.includes("height") && (
              <p className="hint" aria-live="polite">{bmi >= 12 && bmi <= 60 ? `Your BMI is ${bmi}.` : "Used to work out your BMI."}</p>
            )}
          </section>

          {groups.map(({ title, questions }) => (
            <section key={title}>
              <h2>{title}</h2>
              {questions.map(({ name, label, hint }) => (
                <YesNo key={name} label={label} hint={hint} {...field(name)} />
              ))}
            </section>
          ))}

          {place === "india" && (
            <section>
              <h2>Ultrasound (optional)</h2>
              <label className="check">
                <input type="checkbox" checked={scanTicked} onChange={toggleScan} />
                <span>I have an ultrasound report with follicle counts</span>
              </label>
              {withScan && (
                <div className="numbers two">
                  <NumberField label="Left ovary" unit="follicles" {...field("follicles_left")} />
                  <NumberField label="Right ovary" unit="follicles" {...field("follicles_right")} />
                </div>
              )}
            </section>
          )}

          {problem && <p className="problem" role="alert">{problem}</p>}
          <div className="actions">
            <button type="submit" disabled={loading}>{loading ? "Working it out…" : "See my result"}</button>
            <button type="button" className="quiet" onClick={startAgain}>Start again</button>
          </div>
          <p className="hint">Your answers go to this app&apos;s server to work out the score. They aren&apos;t saved.</p>
        </form>

        <aside>
          {result && <Result result={result} answers={result.answers} chart={chart} headingRef={heading} />}
          {model && (
            <>
              {!result && chart}
              <details>
                <summary>How good is the model?</summary>
                <p>
                  In testing it caught {Math.round(model.recall * 100)} of every 100 people with PCOS and missed the rest.
                  Of every 100 people it flagged, {Math.round(model.precision * 100)} had PCOS.
                </p>
                {place === "pakistan" ? (
                  <p>
                    It learned from an online survey of {model.people} students, and only {model.people_with_pcos} of them
                    said they have PCOS. Nobody checked those answers with a doctor, and some students may have PCOS
                    without knowing it. Results for people over 26 are less reliable.
                  </p>
                ) : (
                  <p>
                    A third of the people in this data have PCOS, because they were hospital patients. That&apos;s far more
                    than usual, so your score isn&apos;t your personal chance of having it.
                  </p>
                )}
                {withScan && (
                  <p>Follicle counts are one of the things doctors use to diagnose PCOS, so this version is expected to score better.</p>
                )}
              </details>
            </>
          )}
        </aside>
      </main>
    </>
  );
}

export default App;
