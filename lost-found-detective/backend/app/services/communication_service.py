from email.message import EmailMessage
import smtplib
from typing import Any, Optional

import requests

from app.core.config import Settings
from app.core.exceptions import ConflictError, NotFoundError, ValidationError
from app.repositories.item_repository import ItemRepository
from app.repositories.workflow_repository import WorkflowRepository


def _build_templates(lost_item: dict[str, Any], found_item: dict[str, Any]) -> dict[str, dict[str, str]]:
    lost_title = lost_item.get("title", "Lost Item")
    lost_loc = lost_item.get("location", "Campus")
    lost_name = lost_item.get("reporter_name") or "Student"
    found_title = found_item.get("title", "Found Item")
    found_loc = found_item.get("location", "Campus")
    found_name = found_item.get("reporter_name") or "Finder"

    lost_email_body = (
        f"Hello {lost_name},\n\n"
        "Good news! A potential match has been identified for your lost item.\n\n"
        f"Item: {lost_title}\n"
        f"Reported location: {lost_loc}\n\n"
        "Our campus Lost & Found investigation team has identified an item that may match your report.\n\n"
        "Please log in to Findly to review the match and complete the ownership verification process.\n\n"
        "Please note that this is a potential match, not a confirmation of ownership.\n\n"
        "Regards,\n"
        "Findly Campus Lost & Found Team"
    )

    found_email_body = (
        f"Hello {found_name},\n\n"
        "Thank you for reporting the found item.\n\n"
        f"Item: {found_title}\n"
        f"Found location: {found_loc}\n\n"
        "A student has reported a potentially matching lost item.\n\n"
        "Our campus investigation team is reviewing the reports and coordinating the next steps.\n\n"
        "Please keep the item secure and follow the instructions provided by the investigator.\n\n"
        "Regards,\n"
        "Findly Campus Lost & Found Team"
    )

    lost_wa_body = (
        f"Findly Campus Lost & Found: Hello {lost_name}, a potential match was identified for your lost "
        f"'{lost_title}' (reported near {lost_loc}). Please log in to Findly to review and complete "
        "ownership verification. Note: this is a potential match, not proof of ownership."
    )

    found_wa_body = (
        f"Findly Campus Lost & Found: Hello {found_name}, thank you for logging '{found_title}' "
        f"(found near {found_loc}). A matching lost report is under review. Please keep the item secure "
        "until our team coordinates verified handover."
    )

    return {
        "lost_reporter": {
            "email_template_id": "lost_match_email_v1",
            "whatsapp_template_id": "lost_match_whatsapp_v1",
            "subject": "Possible Match Found for Your Lost Item – Findly",
            "email_body": lost_email_body,
            "whatsapp_body": lost_wa_body,
        },
        "found_reporter": {
            "email_template_id": "found_match_email_v1",
            "whatsapp_template_id": "found_match_whatsapp_v1",
            "subject": "Update Regarding Your Found Item – Findly",
            "email_body": found_email_body,
            "whatsapp_body": found_wa_body,
        },
    }


class CommunicationService:
    """Handles investigator-confirmed Email and WhatsApp notifications with consent & delivery tracking."""

    def __init__(
        self,
        settings: Settings,
        item_repo: ItemRepository,
        workflow_repo: WorkflowRepository,
    ) -> None:
        self.settings = settings
        self.item_repo = item_repo
        self.workflow_repo = workflow_repo

    def _pair_context(
        self, lost_item_id: str, found_item_id: str
    ) -> tuple[dict[str, Any], dict[str, Any], str]:
        lost = self.item_repo.get_by_id(lost_item_id)
        if not lost or lost.get("item_type") != "lost":
            raise NotFoundError("Lost item report not found.")
        found = self.item_repo.get_by_id(found_item_id)
        if not found or found.get("item_type") != "found":
            raise NotFoundError("Found item report not found.")

        review = self.workflow_repo.get_match_review(lost_item_id, found_item_id)
        match_id = str(review["id"]) if review and review.get("id") else f"{lost_item_id}:{found_item_id}"
        return lost, found, match_id

    def _recipient_eligibility(
        self,
        item: dict[str, Any],
        role_label: str,
        channel: str,
        match_id: str,
        existing_logs: list[dict[str, Any]],
    ) -> dict[str, Any]:
        email = (item.get("reporter_email") or "").strip()
        phone = (item.get("reporter_phone") or "").strip()
        name = (item.get("reporter_name") or "").strip() or (
            "Lost Item Reporter" if role_label == "lost_reporter" else "Found Item Reporter"
        )
        consent = True if item.get("contact_consent") is None else bool(item.get("contact_consent"))
        preferred = item.get("preferred_channel") or "email"
        recipient_id = str(
            item.get("reporter_student_key")
            or item.get("reporter_id")
            or f"{role_label}:{item.get('id')}"
        )

        duplicate_sent = any(
            n.get("recipient_id") == recipient_id
            and n.get("channel") == channel
            and n.get("notification_type", "match_coordination") == "match_coordination"
            and n.get("delivery_status") in ("sent", "delivered")
            for n in existing_logs
        )

        eligible = True
        reason = None
        alternative = None

        if not consent:
            eligible = False
            reason = "Recipient has not granted contact consent."
        elif channel == "email" and not email:
            eligible = False
            reason = "No email address on file for this reporter."
            if phone:
                alternative = "whatsapp"
        elif channel == "whatsapp" and not phone:
            eligible = False
            reason = "No WhatsApp-compatible phone number on file for this reporter."
            if email:
                alternative = "email"

        return {
            "recipient_role": role_label,
            "recipient_id": recipient_id,
            "name": name,
            "email": email or None,
            "phone_whatsapp": phone or None,
            "preferred_channel": preferred,
            "contact_consent": consent,
            "channel": channel,
            "eligible": eligible,
            "unavailable_reason": reason,
            "alternative_channel": alternative,
            "already_notified": duplicate_sent,
        }

    def preview_notifications(
        self,
        *,
        lost_item_id: str,
        found_item_id: str,
        channel: str,
        target: str = "both",
    ) -> dict[str, Any]:
        if channel not in ("email", "whatsapp"):
            raise ValidationError("channel must be 'email' or 'whatsapp'")
        if target not in ("lost_reporter", "found_reporter", "both"):
            raise ValidationError("target must be 'lost_reporter', 'found_reporter', or 'both'")

        lost, found, match_id = self._pair_context(lost_item_id, found_item_id)
        review = self.workflow_repo.get_match_review(lost_item_id, found_item_id)
        existing_logs = self.workflow_repo.list_notifications(match_id=match_id)
        templates = _build_templates(lost, found)

        targets = ["lost_reporter", "found_reporter"] if target == "both" else [target]
        previews = []
        for role_label in targets:
            src_item = lost if role_label == "lost_reporter" else found
            elig = self._recipient_eligibility(src_item, role_label, channel, match_id, existing_logs)
            tpl = templates[role_label]
            previews.append(
                {
                    **elig,
                    "template_id": (
                        tpl["email_template_id"] if channel == "email" else tpl["whatsapp_template_id"]
                    ),
                    "subject": tpl["subject"] if channel == "email" else None,
                    "message_preview": tpl["email_body"] if channel == "email" else tpl["whatsapp_body"],
                }
            )

        provider_configured = (
            self.settings.email_configured if channel == "email" else self.settings.whatsapp_configured
        )

        return {
            "match_id": match_id,
            "review_status": review.get("review_status", "pending") if review else "pending",
            "channel": channel,
            "provider_configured": provider_configured,
            "recipients": previews,
        }

    def _dispatch_email(self, to_email: str, subject: str, body: str) -> tuple[str, Optional[str], Optional[str]]:
        if self.settings.resend_api_key and self.settings.smtp_from_email:
            try:
                r = requests.post(
                    "https://api.resend.com/emails",
                    headers={
                        "Authorization": f"Bearer {self.settings.resend_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "from": self.settings.smtp_from_email,
                        "to": [to_email],
                        "subject": subject,
                        "text": body,
                    },
                    timeout=15,
                )
                if r.ok:
                    data = r.json()
                    return "sent", data.get("id"), None
                return "failed", None, f"Resend API error {r.status_code}: {r.text[:200]}"
            except requests.RequestException as exc:
                return "failed", None, f"Email transport error: {exc}"

        if self.settings.smtp_host and self.settings.smtp_user and self.settings.smtp_password:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = self.settings.smtp_from_email or self.settings.smtp_user
            msg["To"] = to_email
            msg.set_content(body)
            try:
                with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=15) as server:
                    if self.settings.smtp_use_tls:
                        server.starttls()
                    server.login(self.settings.smtp_user, self.settings.smtp_password)
                    server.send_message(msg)
                return "sent", f"smtp:{to_email}", None
            except Exception as exc:
                return "failed", None, f"SMTP delivery failed: {exc}"

        return (
            "failed",
            None,
            "Email provider not configured. Set SMTP_HOST/SMTP_USER/SMTP_PASSWORD or RESEND_API_KEY in backend/.env.",
        )

    def _dispatch_whatsapp(
        self,
        to_phone: str,
        body: str,
        template_name: str,
    ) -> tuple[str, Optional[str], Optional[str]]:
        # Option A: Meta WhatsApp Business Cloud API
        if self.settings.whatsapp_access_token and self.settings.whatsapp_phone_number_id:
            url = f"https://graph.facebook.com/v20.0/{self.settings.whatsapp_phone_number_id}/messages"
            payload: dict[str, Any]
            if template_name:
                payload = {
                    "messaging_product": "whatsapp",
                    "to": to_phone.lstrip("+"),
                    "type": "template",
                    "template": {"name": template_name, "language": {"code": "en_US"}},
                }
            else:
                payload = {
                    "messaging_product": "whatsapp",
                    "to": to_phone.lstrip("+"),
                    "type": "text",
                    "text": {"body": body},
                }
            try:
                r = requests.post(
                    url,
                    headers={
                        "Authorization": f"Bearer {self.settings.whatsapp_access_token}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=15,
                )
                if r.ok:
                    msgs = r.json().get("messages") or []
                    msg_id = msgs[0].get("id") if msgs else None
                    return "sent", msg_id, None
                return "failed", None, f"WhatsApp Cloud API error {r.status_code}: {r.text[:200]}"
            except requests.RequestException as exc:
                return "failed", None, f"WhatsApp Cloud API request error: {exc}"

        # Option B: Twilio WhatsApp API
        if self.settings.twilio_account_sid and self.settings.twilio_auth_token and self.settings.twilio_whatsapp_from:
            from_num = self.settings.twilio_whatsapp_from
            if not from_num.startswith("whatsapp:"):
                from_num = f"whatsapp:{from_num}"
            to_num = to_phone if to_phone.startswith("whatsapp:") else f"whatsapp:{to_phone}"
            url = f"https://api.twilio.com/2010-04-01/Accounts/{self.settings.twilio_account_sid}/Messages.json"
            try:
                r = requests.post(
                    url,
                    auth=(self.settings.twilio_account_sid, self.settings.twilio_auth_token),
                    data={"From": from_num, "To": to_num, "Body": body},
                    timeout=15,
                )
                if r.ok:
                    return "sent", r.json().get("sid"), None
                return "failed", None, f"Twilio WhatsApp error {r.status_code}: {r.text[:200]}"
            except requests.RequestException as exc:
                return "failed", None, f"Twilio WhatsApp request error: {exc}"

        return (
            "failed",
            None,
            "WhatsApp provider not configured. Set WHATSAPP_ACCESS_TOKEN/WHATSAPP_PHONE_NUMBER_ID or Twilio credentials in backend/.env.",
        )

    def send_notifications(
        self,
        *,
        lost_item_id: str,
        found_item_id: str,
        channel: str,
        target: str,
        confirm: bool,
        allow_resend: bool = False,
        custom_lost_message: Optional[str] = None,
        custom_found_message: Optional[str] = None,
        custom_subject: Optional[str] = None,
        actor_id: str = "campus-investigator",
        actor_role: str = "investigator",
    ) -> dict[str, Any]:
        if not confirm:
            raise ValidationError("Explicit investigator confirmation is required before sending notifications.")
        if channel not in ("email", "whatsapp"):
            raise ValidationError("channel must be 'email' or 'whatsapp'")
        if target not in ("lost_reporter", "found_reporter", "both"):
            raise ValidationError("target must be 'lost_reporter', 'found_reporter', or 'both'")

        lost, found, match_id = self._pair_context(lost_item_id, found_item_id)
        review = self.workflow_repo.get_match_review(lost_item_id, found_item_id)
        if not review or review.get("review_status") != "approved":
            raise ConflictError("Match must be approved by an investigator before notifying parties.")

        existing_logs = self.workflow_repo.list_notifications(match_id=match_id)
        templates = _build_templates(lost, found)
        targets = ["lost_reporter", "found_reporter"] if target == "both" else [target]

        results = []
        for role_label in targets:
            src_item = lost if role_label == "lost_reporter" else found
            elig = self._recipient_eligibility(src_item, role_label, channel, match_id, existing_logs)
            tpl = templates[role_label]
            template_id = (
                tpl["email_template_id"] if channel == "email" else tpl["whatsapp_template_id"]
            )

            if elig["already_notified"] and not allow_resend:
                raise ConflictError(
                    f"{elig['name']} was already notified via {channel} for this match. "
                    "Pass allow_resend=true to send another update."
                )

            if not elig["eligible"]:
                log_entry = self.workflow_repo.create_notification(
                    {
                        "match_id": match_id,
                        "lost_item_id": lost_item_id,
                        "found_item_id": found_item_id,
                        "recipient_id": elig["recipient_id"],
                        "recipient_role": role_label,
                        "channel": channel,
                        "notification_type": "match_coordination",
                        "template_id": template_id,
                        "delivery_status": "failed",
                        "provider_message_id": None,
                        "error_detail": elig["unavailable_reason"],
                        "initiated_by": actor_id,
                    }
                )
                results.append(log_entry)
                continue

            if channel == "email":
                subj = (custom_subject or "").strip() or tpl["subject"]
                body = (
                    (custom_lost_message if role_label == "lost_reporter" else custom_found_message)
                    or ""
                ).strip() or tpl["email_body"]
                delivery_status, msg_id, err = self._dispatch_email(elig["email"], subj, body)
            else:
                body = (
                    (custom_lost_message if role_label == "lost_reporter" else custom_found_message)
                    or ""
                ).strip() or tpl["whatsapp_body"]
                wa_tpl = (
                    self.settings.whatsapp_template_lost
                    if role_label == "lost_reporter"
                    else self.settings.whatsapp_template_found
                )
                delivery_status, msg_id, err = self._dispatch_whatsapp(
                    elig["phone_whatsapp"], body, wa_tpl
                )

            log_entry = self.workflow_repo.create_notification(
                {
                    "match_id": match_id,
                    "lost_item_id": lost_item_id,
                    "found_item_id": found_item_id,
                    "recipient_id": elig["recipient_id"],
                    "recipient_role": role_label,
                    "channel": channel,
                    "notification_type": "match_coordination",
                    "template_id": template_id,
                    "delivery_status": delivery_status,
                    "provider_message_id": msg_id,
                    "error_detail": err,
                    "initiated_by": actor_id,
                }
            )
            results.append(log_entry)

        self.workflow_repo.log_audit(
            actor_role=actor_role,
            actor_id=actor_id,
            action="send_notifications",
            target_type="match_review",
            target_id=match_id,
            summary=f"Dispatched {channel} notifications to {target} (records={len(results)}).",
        )
        return {"match_id": match_id, "results": results}

    def list_history(self, match_id: Optional[str] = None) -> list[dict[str, Any]]:
        return self.workflow_repo.list_notifications(match_id=match_id)

    def _automated_send_to_item_reporter(
        self,
        *,
        item: dict[str, Any],
        role_label: str,
        match_id: str,
        lost_item_id: str,
        found_item_id: str,
        subject: str,
        email_body: str,
        whatsapp_body: str,
        notification_type: str,
        template_prefix: str,
        existing_logs: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        consent = True if item.get("contact_consent") is None else bool(item.get("contact_consent"))
        if not consent:
            return []

        email = (item.get("reporter_email") or "").strip()
        phone = (item.get("reporter_phone") or "").strip()
        preferred = (item.get("preferred_channel") or "email").strip().lower()
        recipient_id = str(
            item.get("reporter_student_key")
            or item.get("reporter_id")
            or f"{role_label}:{item.get('id')}"
        )

        channels: list[str] = []
        if preferred == "both":
            if email:
                channels.append("email")
            if phone:
                channels.append("whatsapp")
        elif preferred == "whatsapp":
            if phone:
                channels.append("whatsapp")
            elif email:
                channels.append("email")
        else:
            if email:
                channels.append("email")
            elif phone:
                channels.append("whatsapp")

        dispatched: list[dict[str, Any]] = []
        for ch in channels:
            already_done = any(
                n.get("recipient_id") == recipient_id
                and n.get("channel") == ch
                and n.get("notification_type") == notification_type
                and n.get("delivery_status") in ("sent", "delivered")
                for n in existing_logs
            )
            if already_done:
                continue

            if ch == "email":
                if not self.settings.email_configured:
                    status, msg_id, err = "failed", None, "Email provider not configured."
                else:
                    status, msg_id, err = self._dispatch_email(email, subject, email_body)
            else:
                if not self.settings.whatsapp_configured:
                    status, msg_id, err = "failed", None, "WhatsApp provider not configured."
                else:
                    wa_tpl = (
                        self.settings.whatsapp_template_lost
                        if role_label == "lost_reporter"
                        else self.settings.whatsapp_template_found
                    )
                    status, msg_id, err = self._dispatch_whatsapp(phone, whatsapp_body, wa_tpl)

            log_entry = self.workflow_repo.create_notification(
                {
                    "match_id": match_id,
                    "lost_item_id": lost_item_id,
                    "found_item_id": found_item_id,
                    "recipient_id": recipient_id,
                    "recipient_role": role_label,
                    "channel": ch,
                    "notification_type": notification_type,
                    "template_id": f"{template_prefix}_{ch}_v1",
                    "delivery_status": status,
                    "provider_message_id": msg_id,
                    "error_detail": err,
                    "initiated_by": "automated-system",
                }
            )
            dispatched.append(log_entry)
        return dispatched

    def notify_potential_match_automated(self, lost_item_id: str, found_item_id: str) -> list[dict[str, Any]]:
        """Send non-duplicate potential match alerts respecting contact consent and verification policy."""
        lost, found, match_id = self._pair_context(lost_item_id, found_item_id)
        existing_logs = self.workflow_repo.list_notifications(match_id=match_id)
        templates = _build_templates(lost, found)
        results: list[dict[str, Any]] = []
        for role_label, item in (("lost_reporter", lost), ("found_reporter", found)):
            tpl = templates[role_label]
            results.extend(
                self._automated_send_to_item_reporter(
                    item=item,
                    role_label=role_label,
                    match_id=match_id,
                    lost_item_id=lost_item_id,
                    found_item_id=found_item_id,
                    subject=tpl["subject"],
                    email_body=tpl["email_body"],
                    whatsapp_body=tpl["whatsapp_body"],
                    notification_type="automated_potential_match",
                    template_prefix=f"auto_{role_label}",
                    existing_logs=existing_logs,
                )
            )
        return results

    def notify_ownership_confirmed(self, lost_item_id: str, found_item_id: str) -> list[dict[str, Any]]:
        """Notify consented parties once authorized campus staff confirm ownership for handover."""
        lost, found, match_id = self._pair_context(lost_item_id, found_item_id)
        existing_logs = self.workflow_repo.list_notifications(match_id=match_id)
        lost_title = lost.get("title", "Lost Item")
        found_title = found.get("title", "Found Item")
        lost_name = lost.get("reporter_name") or "Student"
        found_name = found.get("reporter_name") or "Finder"
        results: list[dict[str, Any]] = []
        results.extend(
            self._automated_send_to_item_reporter(
                item=lost,
                role_label="lost_reporter",
                match_id=match_id,
                lost_item_id=lost_item_id,
                found_item_id=found_item_id,
                subject="Ownership Verified — Ready for Campus Handover | Findly",
                email_body=(
                    f"Hello {lost_name},\n\n"
                    f"Campus staff have confirmed ownership verification for your lost '{lost_title}'.\n"
                    "Please coordinate collection at the Campus Lost & Found Desk with valid ID.\n\n"
                    "Regards,\nFindly Campus Lost & Found Team"
                ),
                whatsapp_body=(
                    f"Findly: Ownership verified for '{lost_title}'. Please visit the Campus Lost & Found "
                    "Desk with your ID to collect your item."
                ),
                notification_type="ownership_confirmed",
                template_prefix="ownership_confirmed_lost",
                existing_logs=existing_logs,
            )
        )
        results.extend(
            self._automated_send_to_item_reporter(
                item=found,
                role_label="found_reporter",
                match_id=match_id,
                lost_item_id=lost_item_id,
                found_item_id=found_item_id,
                subject="Verified Owner Confirmed for Handover | Findly",
                email_body=(
                    f"Hello {found_name},\n\n"
                    f"Campus staff have confirmed the verified owner for found item '{found_title}'. "
                    "Our desk is coordinating physical handover.\n\n"
                    "Regards,\nFindly Campus Lost & Found Team"
                ),
                whatsapp_body=(
                    f"Findly: Verified owner confirmed for found item '{found_title}'. Campus staff "
                    "are coordinating physical handover."
                ),
                notification_type="ownership_confirmed",
                template_prefix="ownership_confirmed_found",
                existing_logs=existing_logs,
            )
        )
        return results
