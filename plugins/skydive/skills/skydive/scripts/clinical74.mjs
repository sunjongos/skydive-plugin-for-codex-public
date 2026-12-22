// Pure decision helper for clinician-directed tasks. Never submit patient data.
// No permissions, patient or chart identifiers are accepted or persisted.
export function clinicalStep(stage, facts = {}) {
  if (facts.stopped || facts.patientChanged || facts.windowChanged) return "reset"
  if (stage === "draft") return "draft-only"
  if (facts.allowed !== true || facts.directRequest !== true) return "check-scope"
  if (facts.windowUnique !== true || facts.displayOK !== true) return "check-window"
  if (facts.outcomeUnknown || facts.modal || facts.locked) return "hold"
  if (facts.authentication) return "handoff"
  if (!["select","navigate","read","enter","save","order","sign"].includes(stage)) return "hold"
  if (stage === "select") {
    if (facts.exactUnique !== true) return "disambiguate"
    if (facts.alreadySelected) return "verify-selection"
  } else if (facts.patientVerified !== true) return "check-patient"
  if (["enter","save","order","sign"].includes(stage)) {
    if (facts.secondIdentifierVerified !== true || facts.encounterVerified !== true)
      return "check-encounter"
    if (facts.clinicianSpecified !== true || facts.contentVerified !== true) return "review-content"
    if (stage === "sign") return "handoff"
    if (facts.duplicatePossible !== false) return "check-existing"
    if (stage === "enter" && facts.autosave !== false) return "review-save"
    if (facts.confirmedNow !== true) return "confirm-action"
  }
  if (facts.hostConfirmationRequired !== false && facts.confirmedNow !== true)
    return "confirm-action"
  return "one-step-then-verify"
}
