# Changelog: Pinnacle Fire Protection (ACC001)

**Generated:** 2026-03-06T05:57:16.401780Z
**v1 source:** demo_call
**v2 source:** onboarding_call
**Total changes:** 25

## Summary
25 field(s) updated or confirmed during onboarding

## Changes

### `non_emergency_routing_rules.info_to_collect`
- **Before (v1):** `null`
- **After (v2):** `["name", "number", "company name", "brief description of issue"]`
- **Reason:** New field added in onboarding

### `non_emergency_routing_rules.action`
- **Before (v1):** `"collect_and_callback"`
- **After (v2):** `"collect information"`
- **Reason:** Value confirmed/updated in onboarding

### `non_emergency_routing_rules.callback_promise`
- **Before (v1):** `null`
- **After (v2):** `"call back first thing next business day"`
- **Reason:** New field added in onboarding

### `services_supported`
- **Before (v1):** `["fire sprinkler installation", "fire sprinkler maintenance", "fire alarm systems", "fire extinguisher servicing"]`
- **After (v2):** `["fire protection"]`
- **Reason:** List updated in onboarding

### `notes`
- **Before (v1):** `"customer is concerned about calls sounding robotic, especially in emergencies"`
- **After (v2):** `"special handling for 'lawsuit' or 'attorney' mentions"`
- **Reason:** Value confirmed/updated in onboarding

### `call_transfer_rules.business_hours_primary`
- **Before (v1):** `"main office number"`
- **After (v2):** `"main office"`
- **Reason:** Value confirmed/updated in onboarding

### `call_transfer_rules.business_hours_fallback_phone`
- **Before (v1):** `null`
- **After (v2):** `"214-555-0145"`
- **Reason:** Type changed during onboarding update

### `call_transfer_rules.business_hours_primary_phone`
- **Before (v1):** `null`
- **After (v2):** `"214-555-0100"`
- **Reason:** Type changed during onboarding update

### `call_transfer_rules.timeout_seconds`
- **Before (v1):** `null`
- **After (v2):** `30`
- **Reason:** Type changed during onboarding update

### `call_transfer_rules.business_hours_fallback`
- **Before (v1):** `"dispatcher Sarah"`
- **After (v2):** `"Sarah the dispatcher"`
- **Reason:** Value confirmed/updated in onboarding

### `emergency_routing_rules.after_timeout_action`
- **Before (v1):** `null`
- **After (v2):** `"send a text to dispatch and leave the caller with assurance we'll call back within 15 minutes"`
- **Reason:** Type changed during onboarding update

### `emergency_routing_rules.secondary_phone`
- **Before (v1):** `null`
- **After (v2):** `"214-555-0198"`
- **Reason:** New field added in onboarding

### `emergency_routing_rules.primary_phone`
- **Before (v1):** `null`
- **After (v2):** `"214-555-0101"`
- **Reason:** Type changed during onboarding update

### `emergency_routing_rules.timeout_seconds`
- **Before (v1):** `null`
- **After (v2):** `45`
- **Reason:** Type changed during onboarding update

### `emergency_routing_rules.secondary_contact`
- **Before (v1):** `null`
- **After (v2):** `"Mike"`
- **Reason:** New field added in onboarding

### `business_hours.end`
- **Before (v1):** `"5:00/5:30"`
- **After (v2):** `"17:00"`
- **Reason:** Value confirmed/updated in onboarding

### `business_hours.timezone`
- **Before (v1):** `null`
- **After (v2):** `"America/Chicago"`
- **Reason:** Type changed during onboarding update

### `business_hours.start`
- **Before (v1):** `"8:00"`
- **After (v2):** `"08:00"`
- **Reason:** Value confirmed/updated in onboarding

### `business_hours.days`
- **Before (v1):** `"Monday-Friday"`
- **After (v2):** `"Monday through Friday"`
- **Reason:** Value confirmed/updated in onboarding

### `business_hours.confirmed`
- **Before (v1):** `false`
- **After (v2):** `true`
- **Reason:** Value confirmed/updated in onboarding

### `office_hours_flow_summary`
- **Before (v1):** `"calls go to main office number, then dispatcher Sarah if no answer"`
- **After (v2):** `"transfer to main office or dispatcher"`
- **Reason:** Value confirmed/updated in onboarding

### `emergency_definition`
- **Before (v1):** `["Active sprinkler discharge", "fire alarm going off", "active fire", "water damage"]`
- **After (v2):** `["Active sprinkler discharge", "fire alarm activation", "smoke detector going off", "visible fire or water damage from a sprinkler"]`
- **Reason:** List updated in onboarding

### `integration_constraints`
- **Before (v1):** `[]`
- **After (v2):** `["do not create a job for sprinkler emergencies"]`
- **Reason:** List updated in onboarding

### `special_rules`
- **Before (v1):** `["make sure it doesn't sound robotic"]`
- **After (v2):** `["if a caller mentions the word 'lawsuit' or 'attorney', transfer immediately to Janet at 214-555-0199"]`
- **Reason:** List updated in onboarding

### `after_hours_flow_summary`
- **Before (v1):** `"calls go to on-call rotation"`
- **After (v2):** `"collect information and promise callback next business day"`
- **Reason:** Value confirmed/updated in onboarding

## Still Unknown / Needs Follow-up
- confirm business hours end time
- confirm timezone
- confirm primary and fallback phone numbers