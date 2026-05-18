from __future__ import annotations

from typing import Any

from ml.models.radiography_classifier import DISPLAY_LABELS, OUT_OF_SCOPE_LABEL


HIGH_RISK_TERMS = {
    "asma",
    "epoc",
    "copd",
    "diabetes",
    "inmuno",
    "cardio",
    "renal",
    "oncolog",
    "cancer",
}

RESPIRATORY_TERMS = {
    "fiebre",
    "tos",
    "disnea",
    "saturacion",
    "oxigeno",
    "dolor toracico",
    "neumonia",
    "covid",
}


def build_clinical_support(
    prediction: dict[str, Any],
    patient: dict[str, Any] | None = None,
    form_payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build a transparent triage aid from image probabilities and form context."""

    context = _merge_context(patient, form_payload)
    predicted_label = str(prediction.get("prediction") or "")
    display_label = str(
        prediction.get("display_prediction")
        or DISPLAY_LABELS.get(predicted_label, predicted_label)
        or predicted_label
    )
    confidence = _float_or_none(prediction.get("confidence"))
    probabilities = prediction.get("probabilities") or {}
    decision = prediction.get("decision") if isinstance(prediction.get("decision"), dict) else {}

    score = 0
    factors: list[str] = []

    image_points = _image_priority_points(predicted_label, confidence)
    score += image_points
    if predicted_label == OUT_OF_SCOPE_LABEL:
        factors.append("Imagen marcada como anomalia no cubierta por el modelo")
    elif predicted_label and predicted_label != "NORMAL":
        factors.append(f"Imagen clasificada como {display_label}")
    elif predicted_label == "NORMAL":
        factors.append("Imagen clasificada como Normal")
    if decision.get("status") == "review_required":
        factors.append("NORMAL descartado por perfil de imagen; revisar con baja confianza")

    risk_level = str(context.get("risk_level") or "").lower()
    if risk_level == "alta":
        score += 2
        factors.append("Riesgo clinico declarado alto")
    elif risk_level == "media":
        score += 1
        factors.append("Riesgo clinico declarado medio")

    age = _parse_age(context.get("age"))
    if age is not None and age >= 75:
        score += 2
        factors.append("Edad igual o superior a 75")
    elif age is not None and age >= 65:
        score += 1
        factors.append("Edad igual o superior a 65")

    free_text = _context_text(context)
    matched_risk = _matched_terms(free_text, HIGH_RISK_TERMS)
    if matched_risk:
        score += 1
        factors.append(f"Comorbilidades/riesgos: {', '.join(matched_risk[:3])}")

    matched_symptoms = _matched_terms(free_text, RESPIRATORY_TERMS)
    if matched_symptoms:
        score += 1
        factors.append(f"Sintomas o sospechas: {', '.join(matched_symptoms[:3])}")

    clinical_priority = _priority_from_score(score)
    recommendation = _recommendation(predicted_label, clinical_priority)
    differential_note = _differential_note(predicted_label, probabilities, confidence, decision)
    if differential_note:
        factors.append(differential_note)

    return {
        "clinical_priority": clinical_priority,
        "priority_score": score,
        "recommendation": recommendation,
        "factors": factors,
        "image_prediction": predicted_label,
        "image_prediction_display": display_label,
        "decision_status": decision.get("status"),
        "warning": "Soporte a decision: requiere validacion clinica humana.",
    }


def _merge_context(
    patient: dict[str, Any] | None,
    form_payload: dict[str, Any] | None,
) -> dict[str, Any]:
    context: dict[str, Any] = {}
    if patient:
        context.update(patient)
    if form_payload:
        for key, value in form_payload.items():
            if value not in (None, ""):
                context[key] = value
    return context


def _image_priority_points(predicted_label: str, confidence: float | None) -> int:
    if predicted_label == "NORMAL":
        return 0
    if predicted_label == OUT_OF_SCOPE_LABEL:
        return 3
    if not predicted_label:
        return 0
    if confidence is None:
        return 2
    if confidence >= 0.75:
        return 3
    if confidence >= 0.5:
        return 2
    return 1


def _priority_from_score(score: int) -> str:
    if score >= 5:
        return "alta"
    if score >= 2:
        return "media"
    return "baja"


def _recommendation(predicted_label: str, clinical_priority: str) -> str:
    if clinical_priority == "alta":
        return "Revision clinica prioritaria"
    if predicted_label == OUT_OF_SCOPE_LABEL:
        return "Revision medica recomendada por hallazgo fuera de clases entrenadas"
    if predicted_label and predicted_label != "NORMAL":
        return "Revision medica recomendada"
    return "Seguimiento clinico habitual"


def _differential_note(
    predicted_label: str,
    probabilities: dict[str, Any],
    confidence: float | None,
    decision: dict[str, Any] | None = None,
) -> str | None:
    if predicted_label == OUT_OF_SCOPE_LABEL:
        candidate = ""
        if isinstance(decision, dict):
            candidate = str(decision.get("candidate_display_prediction") or "")
        if candidate:
            return (
                f"Candidato descartado por baja evidencia: {candidate}; no diagnostica otras "
                "patologias"
            )
        return "No diagnostica cancer u otras patologias; indica revision fuera de alcance"
    covid = _float_or_none(probabilities.get("COVID19"))
    pneumonia = _float_or_none(probabilities.get("PNEUMONIA"))
    if predicted_label == "COVID19" and covid is not None and pneumonia is not None:
        if abs(covid - pneumonia) <= 0.15:
            return "Probabilidades cercanas entre COVID19 y PNEUMONIA; revisar diferencial"
    if predicted_label in {"COVID19", "PNEUMONIA"} and confidence is not None and confidence < 0.6:
        return "Confianza moderada-baja; revisar imagen y contexto clinico"
    return None


def _context_text(context: dict[str, Any]) -> str:
    parts: list[str] = []
    conditions = context.get("conditions")
    if isinstance(conditions, list):
        parts.extend(str(item) for item in conditions)
    elif conditions:
        parts.append(str(conditions))
    notes = context.get("notes")
    if notes:
        parts.append(str(notes))
    return " ".join(parts).lower()


def _matched_terms(text: str, terms: set[str]) -> list[str]:
    return sorted(term for term in terms if term in text)


def _parse_age(value: Any) -> int | None:
    if value is None:
        return None
    try:
        value_str = str(value).strip()
        return int(value_str) if value_str else None
    except ValueError:
        return None


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
