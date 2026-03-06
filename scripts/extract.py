"""
extract.py - Extract structured Account Memo JSON from call transcripts
Uses Groq free API (llama3) for zero-cost LLM extraction
"""

import os
import json
import re
from groq import Groq

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

DEMO_EXTRACTION_PROMPT = """You are a configuration extraction assistant for Clara Answers, an AI voice agent for service trade businesses.

Your job: Extract ONLY explicitly stated information from this demo call transcript.

RULES:
- Extract ONLY what is explicitly stated. Never invent or assume details.
- If something is unclear or not mentioned, add it to questions_or_unknowns.
- Business hours from demo calls are often approximate - flag them as unconfirmed.
- Return ONLY valid JSON, no explanation, no markdown, no backticks.

Extract into this exact JSON structure:
{
  "account_id": "string (from filename or assign sequentially)",
  "company_name": "string or null",
  "business_hours": {
    "days": "string or null (e.g. Monday-Friday)",
    "start": "string or null (e.g. 08:00)",
    "end": "string or null (e.g. 17:00)",
    "timezone": "string or null",
    "confirmed": false
  },
  "office_address": "string or null",
  "city_state": "string or null",
  "services_supported": ["list of strings"],
  "emergency_definition": ["list of emergency trigger strings - only what was explicitly stated"],
  "emergency_routing_rules": {
    "primary_contact": "string or null",
    "primary_phone": "string or null",
    "fallback_contact": "string or null",
    "fallback_phone": "string or null",
    "timeout_seconds": null,
    "after_timeout_action": "string or null"
  },
  "non_emergency_routing_rules": {
    "action": "string or null (e.g. collect_and_callback, transfer)",
    "contact": "string or null",
    "phone": "string or null"
  },
  "call_transfer_rules": {
    "business_hours_primary": "string or null",
    "business_hours_primary_phone": "string or null",
    "business_hours_fallback": "string or null",
    "business_hours_fallback_phone": "string or null",
    "timeout_seconds": null,
    "transfer_fail_action": "string or null"
  },
  "integration_constraints": ["list of strings - only explicitly stated constraints"],
  "special_rules": ["list of any special handling rules explicitly mentioned"],
  "after_hours_flow_summary": "string or null - brief description of after hours handling",
  "office_hours_flow_summary": "string or null - brief description of business hours handling",
  "software_systems": ["list of software systems mentioned"],
  "questions_or_unknowns": ["list of things that need to be confirmed in onboarding"],
  "notes": "string - any other relevant notes"
}

TRANSCRIPT:
"""

ONBOARDING_EXTRACTION_PROMPT = """You are a configuration extraction assistant for Clara Answers.

Your job: Extract ALL confirmed operational details from this onboarding call transcript.
Onboarding data is authoritative - these are CONFIRMED values, not estimates.

RULES:
- Extract every specific detail: exact phone numbers, exact timeouts, exact rules.
- Return ONLY valid JSON, no explanation, no markdown, no backticks.
- Flag any remaining unknowns in questions_or_unknowns.

Extract into this exact JSON structure:
{
  "account_id": "string",
  "company_name": "string or null",
  "business_hours": {
    "days": "string",
    "start": "string (24hr format e.g. 07:00)",
    "end": "string (24hr format e.g. 17:00)",
    "timezone": "string (e.g. America/Chicago)",
    "confirmed": true
  },
  "office_address": "string or null",
  "city_state": "string or null",
  "services_supported": ["list"],
  "emergency_definition": ["exact list of emergency triggers as stated"],
  "emergency_routing_rules": {
    "primary_contact": "string or null",
    "primary_phone": "string or null",
    "secondary_contact": "string or null",
    "secondary_phone": "string or null",
    "fallback_contact": "string or null",
    "fallback_phone": "string or null",
    "timeout_seconds": null,
    "after_timeout_action": "string describing what happens if all contacts fail"
  },
  "non_emergency_routing_rules": {
    "action": "string",
    "info_to_collect": ["list of fields to collect"],
    "callback_promise": "string or null"
  },
  "call_transfer_rules": {
    "business_hours_primary": "string or null",
    "business_hours_primary_phone": "string or null",
    "business_hours_fallback": "string or null",
    "business_hours_fallback_phone": "string or null",
    "timeout_seconds": null,
    "transfer_fail_action": "string or null"
  },
  "integration_constraints": ["exact constraints as stated"],
  "special_rules": ["exact special handling rules"],
  "after_hours_flow_summary": "string",
  "office_hours_flow_summary": "string",
  "software_systems": ["list"],
  "questions_or_unknowns": ["list - should be minimal after onboarding"],
  "notes": "string"
}

TRANSCRIPT:
"""

def extract_from_transcript(transcript_text: str, call_type: str, account_id: str) -> dict:
    """
    Extract structured data from a transcript using Groq LLM.
    call_type: 'demo' or 'onboarding'
    """
    prompt = DEMO_EXTRACTION_PROMPT if call_type == "demo" else ONBOARDING_EXTRACTION_PROMPT
    
    full_prompt = f"{prompt}\n{transcript_text}\n\nAccount ID: {account_id}"
    
    completion = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a precise data extraction assistant. Return only valid JSON. No markdown, no backticks, no explanation."
            },
            {
                "role": "user", 
                "content": full_prompt
            }
        ],
        temperature=0.1,
        max_tokens=2000
    )
    
    raw_response = completion.choices[0].message.content.strip()
    
    # Clean up any accidental markdown
    raw_response = re.sub(r'^```json\s*', '', raw_response)
    raw_response = re.sub(r'^```\s*', '', raw_response)
    raw_response = re.sub(r'\s*```$', '', raw_response)
    
    try:
        extracted = json.loads(raw_response)
        extracted["account_id"] = account_id  # Always enforce correct account_id
        extracted["_source"] = call_type
        extracted["_extraction_model"] = "llama3-70b-8192"
        return extracted
    except json.JSONDecodeError as e:
        print(f"  WARNING: JSON parse error for {account_id}: {e}")
        # Return minimal fallback with error flag
        return {
            "account_id": account_id,
            "_source": call_type,
            "_extraction_error": str(e),
            "_raw_response": raw_response,
            "questions_or_unknowns": ["EXTRACTION FAILED - manual review required"],
            "notes": f"Extraction failed: {e}"
        }


if __name__ == "__main__":
    # Quick test
    test_transcript = "Client: We are TestCo in Austin, Texas. We do fire protection."
    result = extract_from_transcript(test_transcript, "demo", "TEST001")
    print(json.dumps(result, indent=2))
