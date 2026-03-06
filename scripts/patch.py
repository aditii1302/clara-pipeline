"""
patch.py - Merge onboarding data onto v1 memo to produce v2, with changelog
"""

import json
import copy
from datetime import datetime


def deep_diff(old: any, new: any, path: str = "") -> list:
    """Recursively find differences between two objects. Returns list of change dicts."""
    changes = []
    
    if type(old) != type(new):
        changes.append({
            "field": path,
            "old": old,
            "new": new,
            "reason": "Type changed during onboarding update"
        })
        return changes
    
    if isinstance(old, dict):
        all_keys = set(list(old.keys()) + list(new.keys()))
        for key in all_keys:
            field_path = f"{path}.{key}" if path else key
            if key not in old:
                changes.append({
                    "field": field_path,
                    "old": None,
                    "new": new[key],
                    "reason": "New field added in onboarding"
                })
            elif key not in new:
                pass  # Don't remove fields - preserve v1 data
            else:
                changes.extend(deep_diff(old[key], new[key], field_path))
    
    elif isinstance(old, list):
        if sorted(str(x) for x in old) != sorted(str(x) for x in new):
            changes.append({
                "field": path,
                "old": old,
                "new": new,
                "reason": "List updated in onboarding"
            })
    
    else:
        if old != new and new is not None:
            # Only flag as change if new value is not None (None means not mentioned in onboarding)
            if not (old is None and new in [[], {}, ""]):
                changes.append({
                    "field": path,
                    "old": old,
                    "new": new,
                    "reason": "Value confirmed/updated in onboarding"
                })
    
    return changes


def smart_merge(v1: dict, onboarding: dict) -> dict:
    """
    Merge onboarding data onto v1.
    Rules:
    - Onboarding values override v1 values (onboarding is authoritative)
    - v1 fields NOT mentioned in onboarding are preserved as-is
    - None values in onboarding do NOT overwrite existing v1 values
    - business_hours.confirmed is set to True after onboarding
    """
    merged = copy.deepcopy(v1)
    
    def recursive_merge(base: dict, update: dict):
        for key, value in update.items():
            if value is None:
                # Don't overwrite with None
                continue
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                recursive_merge(base[key], value)
            elif isinstance(value, list):
                if value:  # Only overwrite if new list is non-empty
                    base[key] = value
            else:
                base[key] = value
    
    recursive_merge(merged, onboarding)
    
    # Mark business hours as confirmed after onboarding
    if "business_hours" in merged:
        merged["business_hours"]["confirmed"] = True
    
    # Update metadata
    merged["_source"] = "onboarding"
    merged["_version"] = "v2"
    merged["_onboarding_applied_at"] = datetime.utcnow().isoformat() + "Z"
    
    return merged


def generate_changelog(account_id: str, company_name: str, v1: dict, v2: dict, onboarding: dict) -> dict:
    """Generate a structured changelog between v1 and v2."""
    
    changes = deep_diff(v1, v2)
    
    # Filter out metadata/internal field changes
    meta_fields = {"_source", "_version", "_onboarding_applied_at", "_extraction_model"}
    changes = [c for c in changes if not any(c["field"].startswith(f) for f in meta_fields)]
    
    changelog = {
        "account_id": account_id,
        "company_name": company_name,
        "v1_created_from": "demo_call",
        "v2_created_from": "onboarding_call",
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "total_changes": len(changes),
        "summary": f"{len(changes)} field(s) updated or confirmed during onboarding",
        "changes": changes,
        "fields_still_unknown": v2.get("questions_or_unknowns", [])
    }
    
    return changelog


def apply_patch(v1_memo: dict, onboarding_memo: dict) -> tuple[dict, dict]:
    """
    Apply onboarding patch to v1 memo.
    Returns: (v2_memo, changelog)
    """
    account_id = v1_memo.get("account_id", "UNKNOWN")
    company_name = onboarding_memo.get("company_name") or v1_memo.get("company_name", "Unknown")
    
    v2_memo = smart_merge(v1_memo, onboarding_memo)
    changelog = generate_changelog(account_id, company_name, v1_memo, v2_memo, onboarding_memo)
    
    return v2_memo, changelog


if __name__ == "__main__":
    # Quick test
    v1 = {
        "account_id": "ACC001",
        "company_name": "Pinnacle Fire Protection",
        "business_hours": {
            "days": "Monday-Friday",
            "start": "08:00",
            "end": "17:00",
            "timezone": None,
            "confirmed": False
        },
        "emergency_definition": ["sprinkler discharge"],
        "questions_or_unknowns": ["timezone not confirmed", "exact business hours unclear"]
    }
    
    onboarding = {
        "account_id": "ACC001",
        "business_hours": {
            "days": "Monday-Friday",
            "start": "08:00",
            "end": "17:00",
            "timezone": "America/Chicago",
            "confirmed": True
        },
        "emergency_definition": ["Active sprinkler discharge", "Fire alarm activation", "Smoke detector", "Visible fire or water damage"],
        "questions_or_unknowns": []
    }
    
    v2, changelog = apply_patch(v1, onboarding)
    print("V2 MEMO:")
    print(json.dumps(v2, indent=2))
    print("\nCHANGELOG:")
    print(json.dumps(changelog, indent=2))
