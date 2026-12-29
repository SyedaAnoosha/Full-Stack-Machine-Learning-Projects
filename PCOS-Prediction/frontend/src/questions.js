const IRREGULAR = {
  name: "cycle_irregular",
  label: "Are your periods irregular?",
  hint: "For adults, that usually means fewer than 21 or more than 35 days from the start of one period to the next.",
};
const HAIR = {
  name: "hair_growth",
  label: "Extra hair on your face or body",
  hint: "Thick, dark hair in places like the chin, chest, stomach or back.",
};

/** The two groups of people someone can be compared with. Each has its own model and questions. */
export const PLACES = {
  pakistan: {
    label: "Students in Pakistan",
    note: "570 university students aged 18 to 26",
    path: "/predict/pakistan",
    numbers: ["height", "weight"],
    groups: [
      { title: "Your periods", questions: [IRREGULAR] },
      { title: "Signs and family", questions: [HAIR, { name: "family_pcos", label: "Does your mother or sister have PCOS?" }] },
    ],
  },
  india: {
    label: "Hospital patients in India",
    note: "541 women aged 20 to 48, from Kerala",
    path: "/predict",
    numbers: ["age"],
    groups: [
      { title: "Your periods", questions: [IRREGULAR] },
      {
        title: "Signs you've noticed",
        questions: [
          { name: "weight_gain", label: "Weight gain" },
          HAIR,
          { name: "skin_darkening", label: "Darker patches of skin" },
          { name: "pimples", label: "Pimples" },
        ],
      },
    ],
  },
};

// How each answer is named under "What raised your score most".
export const FACTOR_NAMES = {
  age: "Your age",
  bmi: "Your BMI",
  cycle_irregular: "Irregular periods",
  weight_gain: "Weight gain",
  hair_growth: "Extra hair growth",
  skin_darkening: "Darker patches of skin",
  pimples: "Pimples",
  family_pcos: "PCOS in your family",
  follicles_left: "Follicles in the left ovary",
  follicles_right: "Follicles in the right ovary",
};

export const LIMITS = {
  age: { min: 18, max: 50, message: "Enter an age from 18 to 50. The data doesn't cover other ages." },
  height: { min: 120, max: 210, message: "Enter your height in centimetres, from 120 to 210." },
  weight: { min: 30, max: 200, message: "Enter your weight in kilograms, from 30 to 200." },
  follicles_left: { min: 0, max: 40, whole: true, message: "Enter a whole number from 0 to 40." },
  follicles_right: { min: 0, max: 40, whole: true, message: "Enter a whole number from 0 to 40." },
};

const yesNoFor = place => PLACES[place].groups.flatMap(group => group.questions.map(q => q.name));

export const EMPTY = Object.fromEntries(
  [...Object.keys(LIMITS), ...Object.keys(PLACES).flatMap(yesNoFor)].map(name => [name, ""]),
);

export function bmiFrom(height, weight) {
  const metres = Number(height) / 100;
  return metres > 0 && Number(weight) > 0 ? Math.round((Number(weight) / metres ** 2) * 10) / 10 : null;
}

/** Returns { errors, payload }. payload is null while anything needs fixing. */
export function readForm(form, place, withScan) {
  const errors = {};
  const numbers = [...PLACES[place].numbers, ...(withScan ? ["follicles_left", "follicles_right"] : [])];
  for (const name of numbers) {
    const { min, max, whole, message } = LIMITS[name];
    const value = Number(form[name]);
    const usable = form[name] !== "" && value >= min && value <= max && (!whole || Number.isInteger(value));
    if (!usable) errors[name] = message;
  }
  const yesNo = yesNoFor(place);
  for (const name of yesNo) if (form[name] === "") errors[name] = "Choose yes or no.";

  const bmi = bmiFrom(form.height, form.weight);
  const usesBmi = numbers.includes("height");
  if (usesBmi && !errors.height && !errors.weight && (bmi < 12 || bmi > 60)) {
    errors.weight = `This gives a BMI of ${bmi}, which the model can't use. Check your height and weight.`;
  }
  if (Object.keys(errors).length) return { errors, payload: null };

  const payload = usesBmi ? { bmi } : {};
  for (const name of [...numbers, ...yesNo]) {
    if (name !== "height" && name !== "weight") payload[name] = Number(form[name]);
  }
  return { errors, payload };
}
