const API_BASE = "/api/v1";

const PREDICTION_LABELS = {
  NORMAL: "Normal",
  PNEUMONIA: "Neumonia",
  COVID19: "COVID-19",
  ANOMALIA_NO_CUBIERTA: "Anomalia no cubierta",
};

const elements = {
  patientsCount: document.getElementById("patientsCount"),
  inferenceCount: document.getElementById("inferenceCount"),
  healthStatus: document.getElementById("healthStatus"),
  healthMeta: document.getElementById("healthMeta"),
  patientsTableBody: document.getElementById("patientsTableBody"),
  patientForm: document.getElementById("patientForm"),
  patientFormTitle: document.getElementById("patientFormTitle"),
  patientFormSubmit: document.getElementById("patientFormSubmit"),
  patientFormReset: document.getElementById("patientFormReset"),
  refreshPatients: document.getElementById("refreshPatients"),
  patientImage: document.getElementById("patientImage"),
  patientImagePreview: document.getElementById("patientImagePreview"),
  patientInferenceStatus: document.getElementById("patientInferenceStatus"),
  inferenceResult: document.getElementById("inferenceResult"),
  probabilities: document.getElementById("probabilities"),
  inferenceHistory: document.getElementById("inferenceHistory"),
  refreshInferences: document.getElementById("refreshInferences"),
  lastInference: document.getElementById("lastInference"),
  lastPatient: document.getElementById("lastPatient"),
  toast: document.getElementById("toast"),
};

const state = {
  patients: [],
  inferences: [],
};

function showToast(message) {
  elements.toast.textContent = message;
  elements.toast.classList.add("show");
  setTimeout(() => elements.toast.classList.remove("show"), 2400);
}

async function fetchJson(url, options = {}) {
  const config = { headers: {}, ...options };
  if (config.body && !(config.body instanceof FormData)) {
    config.headers["Content-Type"] = "application/json";
    config.body = JSON.stringify(config.body);
  }
  const response = await fetch(url, config);
  let payload = {};
  try {
    payload = await response.json();
  } catch (error) {
    payload = {};
  }
  if (!response.ok) {
    throw new Error(payload.message || "Request failed");
  }
  return payload;
}

function formatDate(value) {
  if (!value) {
    return "Sin datos";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("es-ES", { dateStyle: "medium", timeStyle: "short" });
}

function riskTag(risk) {
  const normalized = (risk || "").toLowerCase();
  if (normalized === "alta") {
    return "tag high";
  }
  if (normalized === "baja") {
    return "tag low";
  }
  return "tag medium";
}

function formatClinicalPriority(value) {
  if (!value) {
    return "Pendiente";
  }
  return value.charAt(0).toUpperCase() + value.slice(1);
}

function formatPredictionLabel(value, displayValue = "") {
  if (displayValue) {
    return displayValue;
  }
  return PREDICTION_LABELS[value] || value || "Sin etiqueta";
}

function formatModelSuspicion(patient) {
  const suspicion = patient.model_suspicion || patient.last_prediction;
  if (!suspicion) {
    return "Pendiente";
  }
  const label = formatPredictionLabel(suspicion);
  if (typeof patient.model_confidence === "number") {
    return `${label} (${Math.round(patient.model_confidence * 100)}%)`;
  }
  return label;
}

function renderPatients() {
  elements.patientsTableBody.innerHTML = "";
  if (!state.patients.length) {
    const row = document.createElement("tr");
    row.innerHTML = "<td colspan=\"7\">Sin pacientes registrados.</td>";
    elements.patientsTableBody.appendChild(row);
    return;
  }

  state.patients.forEach((patient) => {
    const row = document.createElement("tr");
    row.innerHTML = `
      <td>${patient.id}</td>
      <td>${patient.full_name || ""}</td>
      <td>${patient.age ?? "-"}</td>
      <td>${formatModelSuspicion(patient)}</td>
      <td><span class="${riskTag(patient.clinical_priority)}">${formatClinicalPriority(patient.clinical_priority)}</span></td>
      <td><span class="${riskTag(patient.risk_level)}">${patient.risk_level || "media"}</span></td>
      <td>
        <button class="ghost" data-action="edit" data-id="${patient.id}">Editar</button>
        <button class="ghost" data-action="delete" data-id="${patient.id}">Eliminar</button>
      </td>
    `;
    elements.patientsTableBody.appendChild(row);
  });
}

function renderStats() {
  elements.patientsCount.textContent = state.patients.length.toString();
  elements.inferenceCount.textContent = state.inferences.length.toString();
  const lastInference = state.inferences[0];
  elements.lastInference.textContent = lastInference
    ? `${formatPredictionLabel(lastInference.prediction)} | ${formatDate(lastInference.predicted_at)}`
    : "Sin datos";
  const lastPatient = state.patients[0];
  elements.lastPatient.textContent = lastPatient
    ? `${lastPatient.full_name || lastPatient.id} | ${formatDate(lastPatient.updated_at)}`
    : "Sin datos";
}

function renderHistory() {
  elements.inferenceHistory.innerHTML = "";
  if (!state.inferences.length) {
    const item = document.createElement("li");
    item.className = "history-item";
    item.textContent = "Sin historial disponible.";
    elements.inferenceHistory.appendChild(item);
    return;
  }

  state.inferences.slice(0, 6).forEach((record) => {
    const item = document.createElement("li");
    item.className = "history-item";
    const priority = record.clinical_priority
      ? ` | Prioridad ${formatClinicalPriority(record.clinical_priority)}`
      : "";
    item.innerHTML = `
      <div class="history-title">${formatPredictionLabel(record.prediction)} | ${record.patient_id || "Paciente no asociado"}${priority}</div>
      <div class="history-meta">${formatDate(record.predicted_at)} | ${record.image_ref || "Sin imagen"}</div>
    `;
    elements.inferenceHistory.appendChild(item);
  });
}

function renderProbabilities(probabilities) {
  elements.probabilities.innerHTML = "";
  if (!probabilities || Object.keys(probabilities).length === 0) {
    const empty = document.createElement("p");
    empty.className = "result-meta";
    empty.textContent = "Sin probabilidades disponibles.";
    elements.probabilities.appendChild(empty);
    return;
  }
  Object.entries(probabilities).forEach(([label, value]) => {
    const percentage = Math.round((value || 0) * 100);
    const item = document.createElement("div");
    item.className = "probability";
    item.innerHTML = `
      <div class="probability-label">
        <span>${formatPredictionLabel(label)}</span>
        <span>${percentage}%</span>
      </div>
      <div class="probability-bar">
        <div class="probability-fill" style="width: ${percentage}%;"></div>
      </div>
    `;
    elements.probabilities.appendChild(item);
  });
}

function renderResult(inference) {
  inference = normalizeInferenceForDisplay(inference);
  elements.inferenceResult.innerHTML = "";
  const title = document.createElement("p");
  title.className = "result-label";
  title.textContent = "Resultado del modelo";
  const heading = document.createElement("h4");
  heading.textContent = formatPredictionLabel(
    inference?.prediction,
    inference?.display_prediction,
  );
  const meta = document.createElement("p");
  meta.className = "result-meta";
  if (typeof inference?.confidence === "number") {
    meta.textContent = `Confianza estimada: ${Math.round(inference.confidence * 100)}%`;
  } else if (typeof inference?.candidate_confidence === "number") {
    meta.textContent =
      `Candidato descartado: ${formatPredictionLabel(inference.candidate_prediction, inference.candidate_display_prediction)} ` +
      `(${Math.round(inference.candidate_confidence * 100)}%)`;
  } else {
    meta.textContent = "Confianza no disponible";
  }
  const probabilities = document.createElement("div");
  probabilities.id = "probabilities";
  probabilities.className = "probabilities";
  elements.probabilities = probabilities;
  elements.inferenceResult.appendChild(title);
  elements.inferenceResult.appendChild(heading);
  elements.inferenceResult.appendChild(meta);
  const clinicalSupport = renderClinicalSupport(inference?.clinical_support);
  if (clinicalSupport) {
    elements.inferenceResult.appendChild(clinicalSupport);
  }
  const decisionNote = renderDecisionNote(inference?.decision);
  if (decisionNote) {
    elements.inferenceResult.appendChild(decisionNote);
  }
  elements.inferenceResult.appendChild(probabilities);
  renderProbabilities(inference?.probabilities || {});
}

function normalizeInferenceForDisplay(inference) {
  if (!inference || inference.prediction !== "ANOMALIA_NO_CUBIERTA") {
    return inference;
  }
  const top = topProbability(inference.probabilities || {});
  if (!top || top.value <= 0) {
    return inference;
  }
  const display = formatPredictionLabel(top.label);
  return {
    ...inference,
    prediction: top.label,
    display_prediction: display,
    confidence: top.value,
    decision: {
      status: "accepted",
      message: "Clase seleccionada por mayor probabilidad del modelo.",
      reasons: [],
    },
    clinical_support: {
      clinical_priority: top.label === "NORMAL" ? "baja" : "media",
      recommendation:
        top.label === "NORMAL"
          ? "Seguimiento clinico habitual"
          : "Revision medica recomendada",
      factors: [`Imagen clasificada como ${display}`],
    },
  };
}

function topProbability(probabilities) {
  return Object.entries(probabilities)
    .filter(([label]) => Object.prototype.hasOwnProperty.call(PREDICTION_LABELS, label))
    .map(([label, value]) => ({ label, value: Number(value) || 0 }))
    .sort((left, right) => right.value - left.value)[0];
}

function renderDecisionNote(decision) {
  if (!decision || !["out_of_scope", "review_required"].includes(decision.status)) {
    return null;
  }
  const note = document.createElement("p");
  note.className = "result-meta out-of-scope-note";
  note.textContent =
    decision.message ||
    "La imagen queda fuera del alcance fiable del clasificador y requiere revision clinica.";
  return note;
}

function renderClinicalSupport(support) {
  if (!support) {
    return null;
  }
  const wrapper = document.createElement("div");
  wrapper.className = "clinical-support";

  const priority = document.createElement("p");
  priority.className = "result-meta";
  priority.textContent = `Prioridad ajustada: ${formatClinicalPriority(support.clinical_priority || "")}`;
  wrapper.appendChild(priority);

  if (support.recommendation) {
    const recommendation = document.createElement("p");
    recommendation.className = "result-meta";
    recommendation.textContent = support.recommendation;
    wrapper.appendChild(recommendation);
  }

  const factors = Array.isArray(support.factors) ? support.factors.slice(0, 4) : [];
  if (factors.length) {
    const list = document.createElement("ul");
    list.className = "support-factors";
    factors.forEach((factor) => {
      const item = document.createElement("li");
      item.textContent = factor;
      list.appendChild(item);
    });
    wrapper.appendChild(list);
  }

  return wrapper;
}

async function loadPatients() {
  const payload = await fetchJson(`${API_BASE}/patients`);
  state.patients = payload.patients || [];
  renderPatients();
  renderStats();
}

async function loadInferences() {
  const payload = await fetchJson(`${API_BASE}/inference`);
  state.inferences = payload.inferences || [];
  renderHistory();
  renderStats();
}

async function loadHealth() {
  try {
    const payload = await fetchJson("/api/health");
    const database = payload.database || {};
    const db = database.neondb?.connected ? "NeonDB ok" : "NeonDB off";
    const mongo = database.mongodb?.connected ? "Mongo ok" : "Mongo off";
    elements.healthStatus.textContent = "Operativo";
    elements.healthMeta.textContent = `${db} | ${mongo}`;
  } catch (error) {
    elements.healthStatus.textContent = "Degradado";
    elements.healthMeta.textContent = "Sin respuesta";
  }
}

function resetPatientForm() {
  elements.patientForm.reset();
  elements.patientForm.dataset.editId = "";
  elements.patientFormTitle.textContent = "Registrar paciente";
  elements.patientFormSubmit.textContent = "Guardar paciente";
  elements.patientImagePreview.querySelector("img").style.display = "none";
  elements.patientInferenceStatus.textContent =
    "Puedes guardar el paciente sin imagen o adjuntar una radiografia para inferencia.";
}

function fillPatientForm(patient) {
  elements.patientForm.full_name.value = patient.full_name || "";
  elements.patientForm.age.value = patient.age ?? "";
  elements.patientForm.sex.value = patient.sex || "";
  elements.patientForm.conditions.value = (patient.conditions || []).join(", ");
  elements.patientForm.risk_level.value = patient.risk_level || "media";
  elements.patientForm.notes.value = patient.notes || "";
  elements.patientForm.dataset.editId = patient.id;
  elements.patientFormTitle.textContent = `Editar paciente ${patient.id}`;
  elements.patientFormSubmit.textContent = "Actualizar paciente";
  elements.patientInferenceStatus.textContent =
    "Adjunta una nueva radiografia si quieres actualizar la sospecha IA.";
}

async function handlePatientSubmit(event) {
  event.preventDefault();
  const payload = {
    full_name: elements.patientForm.full_name.value,
    age: elements.patientForm.age.value,
    sex: elements.patientForm.sex.value,
    conditions: elements.patientForm.conditions.value,
    risk_level: elements.patientForm.risk_level.value,
    notes: elements.patientForm.notes.value,
  };
  const editId = elements.patientForm.dataset.editId;
  const imageFile = elements.patientImage.files[0];

  try {
    elements.patientInferenceStatus.textContent = "Guardando paciente...";
    const patientResponse = editId
      ? await fetchJson(`${API_BASE}/patients/${editId}`, { method: "PUT", body: payload })
      : await fetchJson(`${API_BASE}/patients`, { method: "POST", body: payload });
    const patient = patientResponse.patient;

    if (imageFile) {
      elements.patientInferenceStatus.textContent = "Ejecutando inferencia...";
      const inferencePayload = await submitPatientRadiography(patient.id, imageFile, payload);
      renderResult(inferencePayload.inference);
      if (inferencePayload.patient) {
        upsertPatient(inferencePayload.patient);
      }
      await loadInferences();
      elements.patientInferenceStatus.textContent = "Paciente guardado e inferencia registrada.";
      showToast("Paciente guardado con resultado IA");
    } else {
      elements.patientInferenceStatus.textContent = "Paciente guardado.";
      showToast(editId ? "Paciente actualizado" : "Paciente registrado");
    }

    resetPatientForm();
    await loadPatients();
  } catch (error) {
    elements.patientInferenceStatus.textContent = `Error: ${error.message}`;
  }
}

function upsertPatient(patient) {
  const index = state.patients.findIndex((item) => item.id === patient.id);
  if (index >= 0) {
    state.patients[index] = patient;
  } else {
    state.patients.unshift(patient);
  }
  renderPatients();
  renderStats();
}

async function submitPatientRadiography(patientId, imageFile, context) {
  const formData = new FormData();
  formData.append("image", imageFile);
  formData.append("patient_id", patientId);
  formData.append("age", context.age || "");
  formData.append("sex", context.sex || "");
  formData.append("conditions", context.conditions || "");
  formData.append("risk_level", context.risk_level || "");
  formData.append("notes", context.notes || "");
  return fetchJson(`${API_BASE}/predict/radiography/upload`, {
    method: "POST",
    body: formData,
  });
}

async function handlePatientAction(event) {
  const target = event.target;
  if (!(target instanceof HTMLElement)) {
    return;
  }
  const action = target.dataset.action;
  const patientId = target.dataset.id;
  if (!action || !patientId) {
    return;
  }
  const patient = state.patients.find((item) => item.id === patientId);
  if (!patient) {
    return;
  }
  if (action === "edit") {
    fillPatientForm(patient);
  }
  if (action === "delete") {
    await fetchJson(`${API_BASE}/patients/${patientId}`, { method: "DELETE" });
    showToast("Paciente eliminado");
    await loadPatients();
  }
}

function handlePreviewChange() {
  const file = elements.patientImage.files[0];
  const previewImage = elements.patientImagePreview.querySelector("img");
  if (!file) {
    previewImage.style.display = "none";
    elements.patientInferenceStatus.textContent =
      "Puedes guardar el paciente sin imagen o adjuntar una radiografia para inferencia.";
    return;
  }
  const reader = new FileReader();
  reader.onload = (event) => {
    previewImage.src = event.target.result;
    previewImage.style.display = "block";
    elements.patientInferenceStatus.textContent =
      "La radiografia se analizara al guardar el paciente.";
  };
  reader.readAsDataURL(file);
}

function bindScrollButtons() {
  document.querySelectorAll("[data-scroll]").forEach((button) => {
    button.addEventListener("click", () => {
      const target = button.getAttribute("data-scroll");
      if (!target) {
        return;
      }
      const element = document.querySelector(target);
      if (element) {
        element.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    });
  });
}

async function init() {
  bindScrollButtons();
  elements.patientForm.addEventListener("submit", handlePatientSubmit);
  elements.patientFormReset.addEventListener("click", resetPatientForm);
  elements.patientsTableBody.addEventListener("click", handlePatientAction);
  elements.refreshPatients.addEventListener("click", loadPatients);
  elements.refreshInferences.addEventListener("click", loadInferences);
  elements.patientImage.addEventListener("change", handlePreviewChange);

  await Promise.all([loadPatients(), loadInferences(), loadHealth()]);
}

init();
