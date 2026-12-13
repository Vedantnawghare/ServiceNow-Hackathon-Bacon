from dataclasses import dataclass
from datetime import datetime, timezone
import logging
from typing import Any, Dict, Optional
import uuid

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


SERVICENOW_STATUS_MAP = {
    "submitted": "New",
    "adviser_assigned": "Assigned",
    "initial_contact_pending": "Awaiting Initial Contact",
    "appointment_scheduled": "Appointment Scheduled",
    "support_in_progress": "Work in Progress",
    "closed": "Closed Complete",
}

SERVICENOW_PRIORITY_MAP = {
    "standard": "3 - Moderate",
    "elevated": "2 - High",
    "urgent_human_review": "1 - Critical (Human Safety Review)",
}


@dataclass
class ServiceNowSyncResult:
    sys_id: str
    number: str
    mode: str  # "live" | "simulation" | "simulation_fallback"
    sync_status: str  # "synced" | "simulated" | "fallback_simulated"
    payload: Dict[str, Any]
    flow_execution_note: str


class ServiceNowAdapter:
    """
    Adapter for ServiceNow App Engine custom table (x_beacon_wellbeing_case)
    and Flow Designer assignment/SLA workflows.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    @property
    def is_live_configured(self) -> bool:
        return (
            self.settings.SERVICENOW_MODE.lower() == "live"
            and bool(self.settings.SERVICENOW_INSTANCE_URL)
            and bool(self.settings.SERVICENOW_USERNAME)
            and bool(self.settings.SERVICENOW_PASSWORD)
        )

    def build_table_payload(
        self,
        *,
        case_number: str,
        student_identifier: str,
        department_name: str,
        support_category: str,
        student_approved_summary: str,
        preferred_contact_method: str,
        assigned_adviser_name: Optional[str],
        case_status: str,
        priority: str,
        created_at: datetime,
        follow_up_date: Optional[datetime],
        consent_confirmation_ref: str,
    ) -> Dict[str, Any]:
        return {
            "u_case_number": case_number,
            "u_student_identifier": student_identifier,
            "u_department": department_name,
            "u_support_category": support_category,
            "u_student_approved_summary": student_approved_summary,
            "u_preferred_contact_method": preferred_contact_method,
            "u_assigned_adviser": assigned_adviser_name or "Pending Routing",
            "u_case_status": SERVICENOW_STATUS_MAP.get(case_status, case_status),
            "u_priority": SERVICENOW_PRIORITY_MAP.get(priority, priority),
            "u_created_date": created_at.isoformat(),
            "u_follow_up_date": follow_up_date.isoformat() if follow_up_date else None,
            "u_consent_confirmation_ref": consent_confirmation_ref,
        }

    def create_wellbeing_case(self, payload: Dict[str, Any], sequence_hint: int = 101) -> ServiceNowSyncResult:
        if self.is_live_configured:
            url = (
                f"{self.settings.SERVICENOW_INSTANCE_URL.rstrip('/')}"
                f"/api/now/table/{self.settings.SERVICENOW_TABLE_NAME}"
            )
            try:
                with httpx.Client(timeout=self.settings.SERVICENOW_TIMEOUT_SECONDS) as client:
                    resp = client.post(
                        url,
                        auth=(self.settings.SERVICENOW_USERNAME, self.settings.SERVICENOW_PASSWORD),
                        headers={"Accept": "application/json", "Content-Type": "application/json"},
                        json=payload,
                    )
                    resp.raise_for_status()
                    data = resp.json().get("result", {})
                    sys_id = data.get("sys_id") or uuid.uuid4().hex
                    sn_number = data.get("number") or data.get("u_case_number") or f"BWC{sequence_hint:06d}"

                    if self.settings.SERVICENOW_FLOW_WEBHOOK_URL:
                        try:
                            client.post(
                                self.settings.SERVICENOW_FLOW_WEBHOOK_URL,
                                json={"sys_id": sys_id, "case_number": sn_number, **payload},
                            )
                        except Exception as flow_exc:
                            logger.warning("ServiceNow flow webhook optional call failed: %s", flow_exc)

                    return ServiceNowSyncResult(
                        sys_id=sys_id,
                        number=sn_number,
                        mode="live",
                        sync_status="synced",
                        payload=payload,
                        flow_execution_note="Created in live ServiceNow App Engine table and Flow Designer notified.",
                    )
            except Exception as exc:
                logger.warning("ServiceNow live API call failed, entering transparent simulation fallback: %s", exc)
                return self._simulate_create(payload, sequence_hint, mode="simulation_fallback", sync_status="fallback_simulated")

        return self._simulate_create(payload, sequence_hint, mode="simulation", sync_status="simulated")

    def _simulate_create(
        self,
        payload: Dict[str, Any],
        sequence_hint: int,
        mode: str,
        sync_status: str,
    ) -> ServiceNowSyncResult:
        sys_id = uuid.uuid4().hex
        sn_number = f"SNW-BWC-{sequence_hint:05d}"
        enriched_payload = {
            **payload,
            "_servicenow_simulation": {
                "table": self.settings.SERVICENOW_TABLE_NAME,
                "flow_designer_flow": "BEACON Wellbeing Case Routing & SLA Flow",
                "sla_definition": "4h Urgent Human Review"
                if "Critical" in str(payload.get("u_priority", ""))
                else "24h Initial Adviser Contact SLA",
                "simulated_at": datetime.now(timezone.utc).isoformat(),
            },
        }
        return ServiceNowSyncResult(
            sys_id=sys_id,
            number=sn_number,
            mode=mode,
            sync_status=sync_status,
            payload=enriched_payload,
            flow_execution_note=(
                "Simulated ServiceNow REST Table API + Flow Designer execution "
                "(instance credentials not configured; ready for live endpoint)."
            ),
        )

    def update_wellbeing_case(
        self,
        *,
        sys_id: Optional[str],
        sn_number: Optional[str],
        case_status: str,
        priority: str,
        assigned_adviser_name: Optional[str],
        follow_up_date: Optional[datetime],
    ) -> ServiceNowSyncResult:
        patch_payload = {
            "u_case_status": SERVICENOW_STATUS_MAP.get(case_status, case_status),
            "u_priority": SERVICENOW_PRIORITY_MAP.get(priority, priority),
            "u_assigned_adviser": assigned_adviser_name or "Pending Routing",
            "u_follow_up_date": follow_up_date.isoformat() if follow_up_date else None,
        }

        if self.is_live_configured and sys_id:
            url = (
                f"{self.settings.SERVICENOW_INSTANCE_URL.rstrip('/')}"
                f"/api/now/table/{self.settings.SERVICENOW_TABLE_NAME}/{sys_id}"
            )
            try:
                with httpx.Client(timeout=self.settings.SERVICENOW_TIMEOUT_SECONDS) as client:
                    resp = client.patch(
                        url,
                        auth=(self.settings.SERVICENOW_USERNAME, self.settings.SERVICENOW_PASSWORD),
                        headers={"Accept": "application/json", "Content-Type": "application/json"},
                        json=patch_payload,
                    )
                    resp.raise_for_status()
                    return ServiceNowSyncResult(
                        sys_id=sys_id,
                        number=sn_number or "LIVE-CASE",
                        mode="live",
                        sync_status="synced",
                        payload=patch_payload,
                        flow_execution_note="Updated live ServiceNow case record.",
                    )
            except Exception as exc:
                logger.warning("ServiceNow live PATCH failed, recording local simulation state: %s", exc)
                return ServiceNowSyncResult(
                    sys_id=sys_id or uuid.uuid4().hex,
                    number=sn_number or "SNW-BWC-SIM",
                    mode="simulation_fallback",
                    sync_status="fallback_simulated",
                    payload=patch_payload,
                    flow_execution_note="Live ServiceNow unreachable; status transition logged in simulation fallback.",
                )

        return ServiceNowSyncResult(
            sys_id=sys_id or uuid.uuid4().hex,
            number=sn_number or "SNW-BWC-SIM",
            mode="simulation",
            sync_status="simulated",
            payload=patch_payload,
            flow_execution_note="Simulated ServiceNow case status transition synced via adapter.",
        )
