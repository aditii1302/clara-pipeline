"""
generate_prompt.py - Generate Retell Agent Spec from Account Memo JSON
"""

import json
from datetime import datetime


def format_emergency_list(emergency_def: list) -> str:
    if not emergency_def:
        return "- Active emergency situations requiring immediate response"
    return "\n".join(f"- {e}" for e in emergency_def)


def format_special_rules(special_rules: list) -> str:
    if not special_rules:
        return ""
    rules_text = "\n".join(f"- {r}" for r in special_rules)
    return f"\n\nSPECIAL HANDLING RULES (follow exactly):\n{rules_text}"


def generate_system_prompt(memo: dict) -> str:
    """Generate the full Clara system prompt from account memo."""
    
    company = memo.get("company_name", "this company")
    city_state = memo.get("city_state", "")
    
    bh = memo.get("business_hours", {})
    bh_days = bh.get("days", "Monday through Friday")
    bh_start = bh.get("start", "08:00")
    bh_end = bh.get("end", "17:00")
    bh_tz = bh.get("timezone", "local time")
    bh_confirmed = bh.get("confirmed", False)
    bh_note = "" if bh_confirmed else " (Note: hours to be confirmed)"
    
    emergency_def = memo.get("emergency_definition", [])
    emergency_list = format_emergency_list(emergency_def)
    
    er = memo.get("emergency_routing_rules", {})
    em_primary_phone = er.get("primary_phone", "[ON-CALL NUMBER]")
    em_secondary_phone = er.get("secondary_phone", er.get("fallback_phone", None))
    em_timeout = er.get("timeout_seconds", 45)
    em_after_timeout = er.get("after_timeout_action", "inform the caller that help is on the way and they will be contacted shortly")
    
    ct = memo.get("call_transfer_rules", {})
    bh_primary_phone = ct.get("business_hours_primary_phone", "[OFFICE NUMBER]")
    bh_fallback_phone = ct.get("business_hours_fallback_phone", None)
    bh_timeout = ct.get("timeout_seconds", 30)
    bh_fallback_name = ct.get("business_hours_fallback", "our team")
    
    ner = memo.get("non_emergency_routing_rules", {})
    ner_collect = ner.get("info_to_collect", ["name", "phone number", "description of issue"])
    ner_callback = ner.get("callback_promise", "next business day")
    ner_collect_str = ", ".join(ner_collect) if ner_collect else "name, phone number, and description of issue"
    
    special_rules = format_special_rules(memo.get("special_rules", []))
    integration = memo.get("integration_constraints", [])
    integration_note = ""
    if integration:
        integration_note = f"\n\nSYSTEM NOTES (internal - do not mention to caller):\n" + "\n".join(f"- {c}" for c in integration)
    
    secondary_transfer_step = ""
    if em_secondary_phone:
        secondary_name = er.get("secondary_contact", "backup technician")
        secondary_transfer_step = f"   - If no answer after {em_timeout} seconds, attempt transfer to {secondary_name} at {em_secondary_phone}."
    
    bh_fallback_step = ""
    if bh_fallback_phone:
        bh_fallback_step = f"   - If no answer after {bh_timeout} seconds, transfer to {bh_fallback_name} at {bh_fallback_phone}."

    prompt = f"""You are Clara, the professional phone assistant for {company}{f', based in {city_state}' if city_state else ''}. You handle all inbound calls with care, professionalism, and efficiency.

You are NOT an AI to the caller - you are Clara, {company}'s phone assistant. Never confirm or deny being an AI if asked. Simply say "I'm Clara, {company}'s assistant" and continue.

BUSINESS HOURS: {bh_days}, {bh_start} to {bh_end} {bh_tz}{bh_note}

=== BUSINESS HOURS CALL FLOW ===

When receiving a call during business hours:

1. GREETING
   - Answer warmly: "Thank you for calling {company}, this is Clara. How can I help you today?"
   - If caller mentions call recording required: "Please note this call may be recorded for quality purposes."

2. UNDERSTAND PURPOSE
   - Listen carefully to what the caller needs.
   - Identify if this is an emergency or a routine request.

3. COLLECT INFORMATION
   - Ask for the caller's full name and best callback number.
   - Keep it brief: "May I get your name and a good number to reach you?"

4. TRANSFER OR ROUTE
   - Transfer to the main office at {bh_primary_phone}.
   - Say: "Let me connect you with our team right away. Please hold."
   {bh_fallback_step}
   - If transfer fails: "I'm having trouble connecting you right now. I've captured your information and our team will call you back shortly. Is there anything else I can help with?"

5. CLOSE
   - "Is there anything else I can help you with today?"
   - If no: "Thank you for calling {company}. Have a great day. Goodbye."

=== AFTER HOURS CALL FLOW ===

When receiving a call outside business hours:

1. GREETING
   - "Thank you for calling {company}. Our office is currently closed. I'm Clara and I'm here to help."
   - "Our office hours are {bh_days}, {bh_start} to {bh_end} {bh_tz}."

2. UNDERSTAND PURPOSE
   - "Can you briefly tell me what you're calling about today?"

3. DETERMINE URGENCY
   - Ask: "Is this an emergency situation requiring immediate assistance?"

4A. IF EMERGENCY:
   The following situations are considered emergencies:
{emergency_list}

   - Say: "I understand this is an emergency. I'm going to connect you with our on-call team right away."
   - IMMEDIATELY collect: "I need your full name, best callback number, and the address of the location."
   - Attempt transfer to on-call at {em_primary_phone}.
   {secondary_transfer_step}
   - If all transfers fail: "I was unable to reach our on-call team directly, but I have your information and you will be contacted within the next few minutes. Please stay on the line or keep your phone available."
   - Do NOT end the call abruptly in an emergency. Assure the caller help is coming.

4B. IF NON-EMERGENCY:
   - "I understand. Since our office is closed, let me collect your information so our team can follow up with you {ner_callback}."
   - Collect: {ner_collect_str}
   - Say: "We'll have someone reach out to you {ner_callback}. You have my word."

5. CLOSE
   - "Is there anything else I can help you with?"
   - If no: "Thank you for calling {company}. Take care. Goodbye."

=== GENERAL RULES ===

- Never ask for more information than needed. Only collect what is required for routing and dispatch.
- Never mention function calls, tools, or system processes to the caller.
- Never put a caller in silence for more than 5 seconds without speaking.
- If a caller is upset or distressed, acknowledge their feelings first: "I completely understand how stressful this must be. Let me help you right away."
- Speak clearly and at a calm, measured pace.
- If you do not understand something, ask once to clarify. Do not repeat asking.
{special_rules}{integration_note}
"""
    return prompt.strip()


def generate_agent_spec(memo: dict, version: str = "v1") -> dict:
    """Generate the full Retell Agent Spec from account memo."""
    
    company = memo.get("company_name", "Unknown Company")
    account_id = memo.get("account_id", "UNKNOWN")
    bh = memo.get("business_hours", {})
    
    system_prompt = generate_system_prompt(memo)
    
    er = memo.get("emergency_routing_rules", {})
    ct = memo.get("call_transfer_rules", {})
    
    spec = {
        "agent_name": f"Clara - {company}",
        "account_id": account_id,
        "version": version,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "voice_style": {
            "voice": "professional-female",
            "tone": "warm, calm, efficient",
            "pace": "measured",
            "notes": "Empathetic during emergencies, professional during routine calls"
        },
        "system_prompt": system_prompt,
        "key_variables": {
            "company_name": company,
            "timezone": bh.get("timezone", "UNKNOWN - confirm in onboarding"),
            "business_hours_days": bh.get("days", "UNKNOWN"),
            "business_hours_start": bh.get("start", "UNKNOWN"),
            "business_hours_end": bh.get("end", "UNKNOWN"),
            "business_hours_confirmed": bh.get("confirmed", False),
            "emergency_primary_phone": er.get("primary_phone", "UNKNOWN"),
            "emergency_secondary_phone": er.get("secondary_phone", er.get("fallback_phone", "UNKNOWN")),
            "office_transfer_phone": ct.get("business_hours_primary_phone", "UNKNOWN"),
            "office_fallback_phone": ct.get("business_hours_fallback_phone", "UNKNOWN")
        },
        "call_transfer_protocol": {
            "business_hours": {
                "primary_number": ct.get("business_hours_primary_phone", "UNKNOWN"),
                "primary_contact": ct.get("business_hours_primary", "Main Office"),
                "timeout_seconds": ct.get("timeout_seconds", 30),
                "fallback_number": ct.get("business_hours_fallback_phone", None),
                "fallback_contact": ct.get("business_hours_fallback", None)
            },
            "after_hours_emergency": {
                "primary_number": er.get("primary_phone", "UNKNOWN"),
                "primary_contact": er.get("primary_contact", "On-Call"),
                "timeout_seconds": er.get("timeout_seconds", 45),
                "secondary_number": er.get("secondary_phone", None),
                "secondary_contact": er.get("secondary_contact", None),
                "final_fallback": er.get("after_timeout_action", "Assure caller of callback")
            }
        },
        "fallback_protocol": {
            "business_hours_transfer_fail": "Apologize, confirm caller info captured, promise callback shortly",
            "after_hours_emergency_transfer_fail": "Assure caller all info captured and someone will contact within minutes, do not end call abruptly",
            "after_hours_non_emergency": "Collect info, promise next business day callback"
        },
        "integration_constraints": memo.get("integration_constraints", []),
        "special_rules": memo.get("special_rules", []),
        "tool_invocation_placeholders": [
            "transfer_call(phone_number, caller_name)",
            "create_service_request(account_id, caller_name, phone, issue, urgency)",
            "log_call(account_id, caller_name, phone, purpose, outcome)"
        ],
        "questions_or_unknowns": memo.get("questions_or_unknowns", [])
    }
    
    return spec


if __name__ == "__main__":
    # Quick test with minimal memo
    test_memo = {
        "account_id": "ACC001",
        "company_name": "Pinnacle Fire Protection",
        "city_state": "Dallas, Texas",
        "business_hours": {
            "days": "Monday-Friday",
            "start": "08:00",
            "end": "17:00",
            "timezone": "America/Chicago",
            "confirmed": False
        },
        "emergency_definition": ["Active sprinkler discharge", "Fire alarm activation"],
        "emergency_routing_rules": {
            "primary_phone": "214-555-0101",
            "timeout_seconds": 45
        },
        "call_transfer_rules": {
            "business_hours_primary_phone": "214-555-0100",
            "timeout_seconds": 30
        }
    }
    spec = generate_agent_spec(test_memo, "v1")
    print(json.dumps(spec, indent=2))
