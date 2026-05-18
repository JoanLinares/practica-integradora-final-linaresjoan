from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine


def ensure_portal_schema(engine: Engine) -> None:
    with engine.begin() as connection:
        _ensure_portal_schema(connection)


def _ensure_portal_schema(connection: Connection) -> None:
    connection.execute(text("CREATE SCHEMA IF NOT EXISTS portal"))
    connection.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS portal.patients (
                id TEXT PRIMARY KEY,
                full_name TEXT NOT NULL,
                age INTEGER,
                sex TEXT,
                conditions JSONB NOT NULL DEFAULT '[]'::jsonb,
                risk_level TEXT NOT NULL DEFAULT 'media',
                notes TEXT NOT NULL DEFAULT '',
                model_suspicion TEXT,
                model_confidence DOUBLE PRECISION,
                clinical_priority TEXT,
                clinical_summary TEXT,
                last_inference_at TIMESTAMPTZ,
                last_prediction TEXT,
                created_at TIMESTAMPTZ NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL
            )
            """
        )
    )
    connection.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS portal.inferences (
                id TEXT PRIMARY KEY,
                patient_id TEXT REFERENCES portal.patients(id) ON DELETE SET NULL,
                image_ref TEXT NOT NULL,
                prediction TEXT,
                confidence DOUBLE PRECISION,
                probabilities JSONB NOT NULL DEFAULT '{}'::jsonb,
                clinical_priority TEXT,
                clinical_support JSONB NOT NULL DEFAULT '{}'::jsonb,
                predicted_at TIMESTAMPTZ NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                model_ref TEXT NOT NULL,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )
            """
        )
    )
    connection.execute(
        text("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS clinical_priority TEXT")
    )
    connection.execute(
        text("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS clinical_summary TEXT")
    )
    connection.execute(
        text("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS model_suspicion TEXT")
    )
    connection.execute(
        text("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS model_confidence DOUBLE PRECISION")
    )
    connection.execute(
        text("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS last_inference_at TIMESTAMPTZ")
    )
    connection.execute(
        text("ALTER TABLE portal.patients ADD COLUMN IF NOT EXISTS last_prediction TEXT")
    )
    connection.execute(
        text("ALTER TABLE portal.inferences ADD COLUMN IF NOT EXISTS clinical_priority TEXT")
    )
    connection.execute(
        text(
            "ALTER TABLE portal.inferences "
            "ADD COLUMN IF NOT EXISTS clinical_support JSONB NOT NULL DEFAULT '{}'::jsonb"
        )
    )
    connection.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_portal_patients_updated_at "
            "ON portal.patients (updated_at DESC)"
        )
    )
    connection.execute(
        text(
            "CREATE INDEX IF NOT EXISTS ix_portal_inferences_predicted_at "
            "ON portal.inferences (predicted_at DESC)"
        )
    )


def list_patients(engine: Engine) -> list[dict[str, Any]]:
    ensure_portal_schema(engine)
    with engine.connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT id, full_name, age, sex, conditions, risk_level, notes,
                       model_suspicion, model_confidence, clinical_priority,
                       clinical_summary, last_inference_at, last_prediction,
                       created_at, updated_at
                FROM portal.patients
                ORDER BY updated_at DESC, created_at DESC
                """
            )
        )
        return [_row_to_patient(row._mapping) for row in rows]


def get_patient(engine: Engine, patient_id: str) -> dict[str, Any] | None:
    ensure_portal_schema(engine)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT id, full_name, age, sex, conditions, risk_level, notes,
                       model_suspicion, model_confidence, clinical_priority,
                       clinical_summary, last_inference_at, last_prediction,
                       created_at, updated_at
                FROM portal.patients
                WHERE id = :id
                """
            ),
            {"id": patient_id},
        ).first()
        return _row_to_patient(row._mapping) if row else None


def create_patient(engine: Engine, payload: dict[str, Any]) -> dict[str, Any]:
    ensure_portal_schema(engine)
    patient = _new_patient(payload)
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO portal.patients (
                    id, full_name, age, sex, conditions, risk_level, notes,
                    model_suspicion, model_confidence, clinical_priority,
                    clinical_summary, last_inference_at, last_prediction,
                    created_at, updated_at
                )
                VALUES (
                    :id, :full_name, :age, :sex, CAST(:conditions AS jsonb),
                    :risk_level, :notes, :model_suspicion, :model_confidence,
                    :clinical_priority, :clinical_summary, :last_inference_at,
                    :last_prediction, :created_at, :updated_at
                )
                """
            ),
            _patient_params(patient),
        )
    return get_patient(engine, patient["id"]) or _dict_to_patient(patient)


def update_patient(
    engine: Engine,
    patient_id: str,
    payload: dict[str, Any],
) -> dict[str, Any] | None:
    ensure_portal_schema(engine)
    values = _patient_update_values(payload)
    values["id"] = patient_id
    with engine.begin() as connection:
        row = connection.execute(
            text(
                """
                UPDATE portal.patients
                SET full_name = :full_name,
                    age = :age,
                    sex = :sex,
                    conditions = CAST(:conditions AS jsonb),
                    risk_level = :risk_level,
                    notes = :notes,
                    updated_at = :updated_at
                WHERE id = :id
                RETURNING id, full_name, age, sex, conditions, risk_level, notes,
                          model_suspicion, model_confidence, last_inference_at,
                          clinical_priority, clinical_summary, last_prediction,
                          created_at, updated_at
                """
            ),
            values,
        ).first()
        return _row_to_patient(row._mapping) if row else None


def delete_patient(engine: Engine, patient_id: str) -> bool:
    ensure_portal_schema(engine)
    with engine.begin() as connection:
        result = connection.execute(
            text("DELETE FROM portal.patients WHERE id = :id"),
            {"id": patient_id},
        )
    return bool(result.rowcount)


def list_inferences(engine: Engine, limit: int | None = None) -> list[dict[str, Any]]:
    ensure_portal_schema(engine)
    query = """
        SELECT id, patient_id, image_ref, prediction, confidence, probabilities,
               clinical_priority, clinical_support, predicted_at, notes, model_ref, created_at
        FROM portal.inferences
        ORDER BY predicted_at DESC, created_at DESC
    """
    params: dict[str, Any] = {}
    if limit is not None:
        query += " LIMIT :limit"
        params["limit"] = max(limit, 1)

    with engine.connect() as connection:
        rows = connection.execute(text(query), params)
        return [_row_to_inference(row._mapping) for row in rows]


def save_inference_record(engine: Engine, record: dict[str, Any]) -> dict[str, Any]:
    ensure_portal_schema(engine)
    prediction = _final_prediction(record)
    confidence = _float_or_none(record.get("confidence"))
    clinical_support = (
        record.get("clinical_support", {})
        if isinstance(record.get("clinical_support"), dict)
        else {}
    )
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO portal.inferences (
                    id, patient_id, image_ref, prediction, confidence,
                    probabilities, clinical_priority, clinical_support,
                    predicted_at, notes, model_ref
                )
                VALUES (
                    :id, :patient_id, :image_ref, :prediction, :confidence,
                    CAST(:probabilities AS jsonb), :clinical_priority,
                    CAST(:clinical_support AS jsonb), :predicted_at, :notes, :model_ref
                )
                """
            ),
            {
                **record,
                "prediction": prediction,
                "confidence": confidence,
                "probabilities": json.dumps(record.get("probabilities", {}), ensure_ascii=True),
                "clinical_support": json.dumps(
                    clinical_support,
                    ensure_ascii=True,
                ),
            },
        )

        patient_id = record.get("patient_id")
        if patient_id:
            connection.execute(
                text(
                    """
                    UPDATE portal.patients
                    SET model_suspicion = :prediction,
                        model_confidence = :confidence,
                        clinical_priority = :clinical_priority,
                        clinical_summary = :clinical_summary,
                        last_prediction = :prediction,
                        last_inference_at = :predicted_at,
                        updated_at = :predicted_at
                    WHERE id = :patient_id
                    """
                ),
                {
                    "patient_id": patient_id,
                    "prediction": prediction,
                    "confidence": confidence,
                    "clinical_priority": record.get("clinical_priority"),
                    "clinical_summary": clinical_support.get("recommendation"),
                    "predicted_at": record.get("predicted_at"),
                },
            )
    record["prediction"] = prediction
    record["confidence"] = confidence
    return record


def _final_prediction(record: dict[str, Any]) -> str | None:
    prediction = record.get("prediction")
    if prediction:
        return str(prediction)
    support = record.get("clinical_support")
    if isinstance(support, dict) and support.get("image_prediction"):
        return str(support["image_prediction"])
    return None


def _new_patient(payload: dict[str, Any]) -> dict[str, Any]:
    now = datetime.now(timezone.utc)
    return {
        "id": f"PAT-{uuid.uuid4().hex[:8].upper()}",
        "full_name": str(payload.get("full_name", "")).strip(),
        "age": _parse_age(payload.get("age")),
        "sex": str(payload.get("sex", "")).strip(),
        "conditions": _normalize_conditions(payload.get("conditions")),
        "risk_level": str(payload.get("risk_level", "media")).strip() or "media",
        "notes": str(payload.get("notes", "")).strip(),
        "model_suspicion": None,
        "model_confidence": None,
        "clinical_priority": None,
        "clinical_summary": None,
        "last_inference_at": None,
        "last_prediction": None,
        "created_at": now,
        "updated_at": now,
    }


def _patient_update_values(payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "full_name": str(payload.get("full_name", "")).strip(),
        "age": _parse_age(payload.get("age")),
        "sex": str(payload.get("sex", "")).strip(),
        "conditions": json.dumps(
            _normalize_conditions(payload.get("conditions")),
            ensure_ascii=True,
        ),
        "risk_level": str(payload.get("risk_level", "media")).strip() or "media",
        "notes": str(payload.get("notes", "")).strip(),
        "updated_at": datetime.now(timezone.utc),
    }


def _patient_params(patient: dict[str, Any]) -> dict[str, Any]:
    return {
        **patient,
        "conditions": json.dumps(patient.get("conditions", []), ensure_ascii=True),
    }


def _parse_age(value: Any) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    value_str = str(value).strip()
    if not value_str:
        return None
    try:
        return int(value_str)
    except ValueError:
        return None


def _normalize_conditions(value: Any) -> list[str]:
    if isinstance(value, list):
        parts = value
    elif isinstance(value, str):
        parts = value.split(",")
    else:
        return []
    return [str(part).strip() for part in parts if str(part).strip()]


def _row_to_patient(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "full_name": row["full_name"],
        "age": row["age"],
        "sex": row["sex"] or "",
        "conditions": _json_value(row["conditions"], []),
        "risk_level": row["risk_level"],
        "notes": row["notes"] or "",
        "model_suspicion": row["model_suspicion"],
        "model_confidence": _float_or_none(row["model_confidence"]),
        "clinical_priority": row["clinical_priority"],
        "clinical_summary": row["clinical_summary"],
        "last_inference_at": _iso_or_none(row["last_inference_at"]),
        "last_prediction": row["last_prediction"],
        "created_at": _iso_or_none(row["created_at"]),
        "updated_at": _iso_or_none(row["updated_at"]),
    }


def _dict_to_patient(patient: dict[str, Any]) -> dict[str, Any]:
    return {
        **patient,
        "created_at": _iso_or_none(patient.get("created_at")),
        "updated_at": _iso_or_none(patient.get("updated_at")),
        "last_inference_at": _iso_or_none(patient.get("last_inference_at")),
    }


def _row_to_inference(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "patient_id": row["patient_id"],
        "image_ref": row["image_ref"],
        "prediction": row["prediction"],
        "confidence": _float_or_none(row["confidence"]),
        "probabilities": _json_value(row["probabilities"], {}),
        "clinical_priority": row["clinical_priority"],
        "clinical_support": _json_value(row["clinical_support"], {}),
        "predicted_at": _iso_or_none(row["predicted_at"]),
        "notes": row["notes"] or "",
        "model_ref": row["model_ref"],
        "created_at": _iso_or_none(row["created_at"]),
    }


def _json_value(value: Any, default: Any) -> Any:
    if value is None:
        return default
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return default
    return value


def _iso_or_none(value: Any) -> str | None:
    if value is None:
        return None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def _float_or_none(value: Any) -> float | None:
    if value is None:
        return None
    return float(value)
