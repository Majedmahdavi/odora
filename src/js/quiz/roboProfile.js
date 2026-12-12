// Stable option identifiers from ROBO DS-C6. Optional fields may be skipped.
export const ROBO_FIELDS = [
  { id: "Q1_audio", options: ["bass", "mid", "high"], required: true },
  { id: "Q2_color", options: ["blue_teal", "green", "violet_pink", "orange_red"], required: true },
  { id: "Q3_mood", options: ["calm", "energy"] },
  { id: "Q4_btype", options: ["warm", "neutral", "cool"] },
  { id: "Q5_diet", options: ["balanced", "protein", "plant"] },
  { id: "Q6_activity", options: ["low", "medium", "high"] },
];
export const ROBO_AVOIDANCES = ["hospital_clinical", "chlorine_detergent", "soap_antiseptic"];

export function isRoboComplete(profile) {
  return ROBO_FIELDS.filter((field) => field.required)
    .every((field) => field.options.includes(profile?.[field.id]));
}
