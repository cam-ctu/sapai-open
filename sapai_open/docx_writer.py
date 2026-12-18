"""Render SAPDraft section outputs into the KCTU Jinja2 Word template."""

from __future__ import annotations

import json
import re
from datetime import date
from io import BytesIO
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from docxtpl import DocxTemplate

if TYPE_CHECKING:
    from .chat import ChatBackend
    from .pipeline import SAPDraft

DEFAULT_TEMPLATE = Path(__file__).resolve().parent / "templates" / "sapai_kcl_template_v0.2_clean.docx"

# Exact Jinja2 variables present in kctu_sap_template.docx
TEMPLATE_FIELDS = [
    "title",
    "trial_acronym",
    "isrctn_number",
    "protocol_version",
    "protocol_version_date",
    "name_of_cheif_investigator",
    "investigators",
    "trial_manager",
    "senior_statistician",
    "trial_statisticians",
    "health_economist",
    "description_of_trial",
    "primary_objectives",
    "secondary_objectives",
    "trial_design",
    "randomisation_method",
    "randomisation_implementation",
    "duration_of_treatment",
    "follow_up_timepoints",
    "visit_windows",
    "data_collection_procedures",
    "inclusion_criteria",
    "exclusion_criteria",
    "primary_outcome_measures",
    "secondary_outcome_measures",
    "mediator_of_treatment",
    "moderator_of_treatment",
    "process_indicators",
    "adverse_events",
    "sample_size",
    "timing_of_analysis",
    "adherence_to_treatment",
    "descriptive_of_intervention",
    "descriptive_concomitant_medications",
    "visit_window_deviation",
    "primary_estimand",
    "estimand_population",
    "estimand_endpoint",
    "estimand_tcond",
    "estimand_popsum",
    "estimand_intercurrent",
    "primary_analysis_model",
    "intercurrent_events_and_analysis",
    "secondary_analysis",
    "model_assumption_checks",
    "multiple_comparisons",
    "missing_data_sensitivity_analysis",
    "analysis_for_noncompliance",
    "other_sensitivity_analysis",
    "subgroup_analysis",
    "any_exploratory_mediator_and_moderator_analysis",
    "interim_analysis",
    "table_outcomes",
    "missing_items_in_scales",
]

# Direct fallback mapping from the 17 pipeline keys to KCTU template fields
DIRECT_SECTION_MAP = {
    "admin": "title",
    "introduction": "description_of_trial",
    "study_design": "trial_design",
    "randomisation": "randomisation_method",
    "sample_size": "sample_size",
    "interim_analysis": "interim_analysis",
    "timing": "timing_of_analysis",
    "analysis_considerations": "multiple_comparisons",
    "trial_population": "inclusion_criteria",
    "endpoint": "primary_outcome_measures",
    "inferential_analysis": "primary_analysis_model",
    "assumptions_sensitivity": "model_assumption_checks",
    "subgroup_analysis": "subgroup_analysis",
    "missing_data": "missing_data_sensitivity_analysis",
    "additional_analysis": "any_exploratory_mediator_and_moderator_analysis",
    "harms": "adverse_events",
}


def _extract_template_json(draft: "SAPDraft", chat: "ChatBackend") -> dict[str, str]:
    """Use the LLM once to split the 17 generated SAP sections into KCTU template fields."""
    combined_sections = "\n\n".join(
        f"### {sec.title} ({sec.key})\n{draft.sections.get(sec.key, '')}"
        for sec in draft.section_order
        if draft.sections.get(sec.key)
    )

    system_msg = (
        "You are a clinical trial statistician formatting an already-drafted Statistical Analysis Plan "
        "into a structured JSON dictionary for a Word template. Return ONLY valid JSON with the exact keys requested. "
        "Do not invent information not present in the source text; leave unavailable fields as empty strings \"\"."
    )

    prompt = (
        f"Map the following drafted SAP sections into a single JSON object containing ONLY these exact keys:\n"
        f"{json.dumps(TEMPLATE_FIELDS)}\n\n"
        "Rules:\n"
        "- Preserve the statistical content faithfully from the drafted sections.\n"
        "- For 'primary_objectives', 'secondary_objectives', 'follow_up_timepoints', 'visit_windows', "
        "'inclusion_criteria', and 'exclusion_criteria', separate distinct items with a single newline '\\n'.\n"
        "- Break down the primary estimand into 'primary_estimand' plus the 5 ICH E9(R1) attributes: "
        "'estimand_population', 'estimand_endpoint', 'estimand_tcond', 'estimand_popsum', 'estimand_intercurrent'.\n"
        "- Separate primary analysis ('primary_analysis_model') from secondary analysis ('secondary_analysis').\n\n"
        f"Drafted SAP Content:\n{combined_sections}"
    )

    raw_response = chat.get_response(prompt=prompt, system_message=system_msg)
    # Strip markdown code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_response.strip(), flags=re.IGNORECASE)
    parsed = json.loads(cleaned)
    return {k: str(v) if v is not None else "" for k, v in parsed.items() if k in TEMPLATE_FIELDS}


def build_sap_docx(
    draft: "SAPDraft",
    model_label: str,
    chat: Optional["ChatBackend"] = None,
    template_path: Path | BytesIO = DEFAULT_TEMPLATE,
) -> bytes:
    """Render a SAPDraft into the KCTU .docx template and return its bytes."""
    doc = DocxTemplate(template_path)

    # Initialise all template variables as empty strings so Jinja2 loops never fail
    context: dict[str, str] = {field: "" for field in TEMPLATE_FIELDS}
    context["todays_date"] = date.today().isoformat()
    context["template_prompt_version"] = f"prompts_paper_v1 ({model_label})"

    # Populate directly mapped sections first as a baseline
    for sec_key, tpl_key in DIRECT_SECTION_MAP.items():
        if sec_key in draft.errors:
            context[tpl_key] = f"[Generation failed for {sec_key}: {draft.errors[sec_key]}]"
        elif draft.sections.get(sec_key):
            context[tpl_key] = draft.sections[sec_key].strip()

    # If a ChatBackend is provided, perform structured extraction across all 54 template fields
    if chat is not None:
        try:
            extracted = _extract_template_json(draft, chat)
            for k, v in extracted.items():
                if v.strip():
                    context[k] = v.strip()
        except Exception:
            # Fall back gracefully to DIRECT_SECTION_MAP if JSON parsing fails
            pass

    doc.render(context)

    buf = BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()
