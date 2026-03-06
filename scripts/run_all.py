"""
run_all.py - Main batch pipeline runner
Processes all demo + onboarding transcripts end-to-end

Usage:
    python run_all.py                    # Run full pipeline
    python run_all.py --demo-only        # Only run Pipeline A (demo -> v1)
    python run_all.py --account ACC001   # Run specific account only
"""

import os
import sys
import json
import argparse
import logging
from pathlib import Path
from datetime import datetime

# Add scripts dir to path
sys.path.insert(0, str(Path(__file__).parent))

from extract import extract_from_transcript
from generate_prompt import generate_agent_spec
from patch import apply_patch

# ── Setup ──────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent.parent
TRANSCRIPTS_DIR = BASE_DIR / "transcripts"
OUTPUTS_DIR = BASE_DIR / "outputs" / "accounts"
CHANGELOG_DIR = BASE_DIR / "changelog"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(BASE_DIR / "pipeline.log")
    ]
)
log = logging.getLogger("clara-pipeline")


def save_json(data: dict, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    log.info(f"  Saved: {path.relative_to(BASE_DIR)}")


def load_json(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def get_account_id_from_filename(filename: str) -> str:
    """Extract account ID from filename like ACC001_demo.txt -> ACC001"""
    return filename.split("_")[0]


def discover_accounts() -> list[str]:
    """Find all account IDs from demo transcripts."""
    demo_dir = TRANSCRIPTS_DIR / "demo"
    accounts = []
    for f in sorted(demo_dir.glob("*.txt")):
        acc_id = get_account_id_from_filename(f.name)
        if acc_id not in accounts:
            accounts.append(acc_id)
    return accounts


# ── Pipeline A: Demo -> v1 ─────────────────────────────────────────────────────
def run_pipeline_a(account_id: str) -> bool:
    """Process demo call -> extract memo -> generate agent spec v1"""
    log.info(f"[Pipeline A] Processing {account_id}...")
    
    # Find demo transcript
    demo_file = TRANSCRIPTS_DIR / "demo" / f"{account_id}_demo.txt"
    if not demo_file.exists():
        log.warning(f"  No demo transcript found for {account_id}, skipping.")
        return False
    
    # Check idempotency - don't reprocess if v1 already exists (unless forced)
    v1_memo_path = OUTPUTS_DIR / account_id / "v1" / "memo.json"
    if v1_memo_path.exists():
        log.info(f"  v1 already exists for {account_id}, skipping (idempotent). Delete to reprocess.")
        return True
    
    # Read transcript
    transcript = demo_file.read_text(encoding="utf-8")
    log.info(f"  Read transcript: {len(transcript)} chars")
    
    # Extract structured memo
    log.info(f"  Extracting account memo via LLM...")
    memo = extract_from_transcript(transcript, "demo", account_id)
    
    if "_extraction_error" in memo:
        log.error(f"  Extraction failed for {account_id}: {memo['_extraction_error']}")
        save_json(memo, OUTPUTS_DIR / account_id / "v1" / "memo_error.json")
        return False
    
    # Save memo
    save_json(memo, OUTPUTS_DIR / account_id / "v1" / "memo.json")
    
    # Generate agent spec
    log.info(f"  Generating agent spec v1...")
    spec = generate_agent_spec(memo, "v1")
    save_json(spec, OUTPUTS_DIR / account_id / "v1" / "agent_spec.json")
    
    # Save system prompt as readable .txt
    prompt_path = OUTPUTS_DIR / account_id / "v1" / "system_prompt.txt"
    prompt_path.write_text(spec["system_prompt"])
    log.info(f"  Saved: {prompt_path.relative_to(BASE_DIR)}")
    
    log.info(f"  ✓ Pipeline A complete for {account_id}")
    return True


# ── Pipeline B: Onboarding -> v2 ──────────────────────────────────────────────
def run_pipeline_b(account_id: str) -> bool:
    """Process onboarding call -> patch v1 -> generate agent spec v2 + changelog"""
    log.info(f"[Pipeline B] Processing {account_id}...")
    
    # Check v1 exists
    v1_memo_path = OUTPUTS_DIR / account_id / "v1" / "memo.json"
    if not v1_memo_path.exists():
        log.warning(f"  v1 memo not found for {account_id}. Run Pipeline A first.")
        return False
    
    # Find onboarding transcript
    onboarding_file = TRANSCRIPTS_DIR / "onboarding" / f"{account_id}_onboarding.txt"
    if not onboarding_file.exists():
        log.warning(f"  No onboarding transcript found for {account_id}, skipping.")
        return False
    
    # Check idempotency
    v2_memo_path = OUTPUTS_DIR / account_id / "v2" / "memo.json"
    if v2_memo_path.exists():
        log.info(f"  v2 already exists for {account_id}, skipping (idempotent). Delete to reprocess.")
        return True
    
    # Load v1
    v1_memo = load_json(v1_memo_path)
    
    # Read onboarding transcript
    transcript = onboarding_file.read_text(encoding="utf-8")
    log.info(f"  Read onboarding transcript: {len(transcript)} chars")
    
    # Extract onboarding updates
    log.info(f"  Extracting onboarding updates via LLM...")
    onboarding_memo = extract_from_transcript(transcript, "onboarding", account_id)
    
    if "_extraction_error" in onboarding_memo:
        log.error(f"  Onboarding extraction failed for {account_id}")
        save_json(onboarding_memo, OUTPUTS_DIR / account_id / "v2" / "onboarding_error.json")
        return False
    
    # Save raw onboarding extract
    save_json(onboarding_memo, OUTPUTS_DIR / account_id / "v2" / "onboarding_extract.json")
    
    # Apply patch: v1 + onboarding -> v2
    log.info(f"  Merging v1 + onboarding -> v2...")
    v2_memo, changelog = apply_patch(v1_memo, onboarding_memo)
    
    # Save v2 memo
    save_json(v2_memo, OUTPUTS_DIR / account_id / "v2" / "memo.json")
    
    # Generate v2 agent spec
    log.info(f"  Generating agent spec v2...")
    v2_spec = generate_agent_spec(v2_memo, "v2")
    save_json(v2_spec, OUTPUTS_DIR / account_id / "v2" / "agent_spec.json")
    
    # Save v2 system prompt
    prompt_path = OUTPUTS_DIR / account_id / "v2" / "system_prompt.txt"
    prompt_path.write_text(v2_spec["system_prompt"])
    log.info(f"  Saved: {prompt_path.relative_to(BASE_DIR)}")
    
    # Save changelog
    changelog_path = CHANGELOG_DIR / f"{account_id}_changes.json"
    save_json(changelog, changelog_path)
    
    # Also save changelog markdown for readability
    md_path = CHANGELOG_DIR / f"{account_id}_changes.md"
    md_content = generate_changelog_md(changelog)
    md_path.write_text(md_content)
    log.info(f"  Saved changelog: {changelog_path.relative_to(BASE_DIR)}")
    
    log.info(f"  ✓ Pipeline B complete for {account_id} ({changelog['total_changes']} changes)")
    return True


def generate_changelog_md(changelog: dict) -> str:
    """Generate human-readable markdown changelog."""
    lines = [
        f"# Changelog: {changelog['company_name']} ({changelog['account_id']})",
        f"",
        f"**Generated:** {changelog['generated_at']}",
        f"**v1 source:** {changelog['v1_created_from']}",
        f"**v2 source:** {changelog['v2_created_from']}",
        f"**Total changes:** {changelog['total_changes']}",
        f"",
        f"## Summary",
        f"{changelog['summary']}",
        f"",
        f"## Changes",
    ]
    
    for c in changelog["changes"]:
        lines.append(f"")
        lines.append(f"### `{c['field']}`")
        lines.append(f"- **Before (v1):** `{json.dumps(c['old'])}`")
        lines.append(f"- **After (v2):** `{json.dumps(c['new'])}`")
        lines.append(f"- **Reason:** {c['reason']}")
    
    if changelog.get("fields_still_unknown"):
        lines.append(f"")
        lines.append(f"## Still Unknown / Needs Follow-up")
        for u in changelog["fields_still_unknown"]:
            lines.append(f"- {u}")
    else:
        lines.append(f"")
        lines.append(f"## Still Unknown")
        lines.append(f"None — all fields confirmed during onboarding. ✓")
    
    return "\n".join(lines)


# ── Summary Report ────────────────────────────────────────────────────────────
def generate_summary_report(accounts: list[str], results: dict):
    """Generate a batch summary report."""
    report = {
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "total_accounts": len(accounts),
        "pipeline_a_results": {},
        "pipeline_b_results": {},
        "overall_status": "complete"
    }
    
    for acc in accounts:
        report["pipeline_a_results"][acc] = "success" if results.get(f"{acc}_a") else "failed"
        report["pipeline_b_results"][acc] = "success" if results.get(f"{acc}_b") else "failed/skipped"
    
    failures = [k for k, v in {**report["pipeline_a_results"], **report["pipeline_b_results"]}.items() if v == "failed"]
    if failures:
        report["overall_status"] = f"partial - {len(failures)} failures"
    
    save_json(report, BASE_DIR / "outputs" / "batch_summary.json")
    
    print("\n" + "="*60)
    print("BATCH SUMMARY")
    print("="*60)
    for acc in accounts:
        a_status = "✓" if results.get(f"{acc}_a") else "✗"
        b_status = "✓" if results.get(f"{acc}_b") else "✗"
        print(f"  {acc}: Demo(v1)={a_status}  Onboarding(v2)={b_status}")
    print(f"\nOverall: {report['overall_status']}")
    print("="*60)


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description="Clara Pipeline Batch Runner")
    parser.add_argument("--demo-only", action="store_true", help="Only run Pipeline A")
    parser.add_argument("--onboarding-only", action="store_true", help="Only run Pipeline B")
    parser.add_argument("--account", type=str, help="Process specific account only")
    parser.add_argument("--force", action="store_true", help="Reprocess even if outputs exist")
    args = parser.parse_args()
    
    # Check API key
    if not os.environ.get("GROQ_API_KEY"):
        log.error("GROQ_API_KEY environment variable not set!")
        log.error("Get a free key at: https://console.groq.com")
        log.error("Then run: export GROQ_API_KEY=your_key_here")
        sys.exit(1)
    
    # If force, clear existing outputs for reprocessing
    if args.force and args.account:
        import shutil
        acc_dir = OUTPUTS_DIR / args.account
        if acc_dir.exists():
            shutil.rmtree(acc_dir)
            log.info(f"Cleared existing outputs for {args.account}")
    
    # Discover accounts
    accounts = [args.account] if args.account else discover_accounts()
    log.info(f"Found {len(accounts)} account(s): {', '.join(accounts)}")
    
    CHANGELOG_DIR.mkdir(parents=True, exist_ok=True)
    
    results = {}
    
    for account_id in accounts:
        print(f"\n{'─'*50}")
        print(f"Processing: {account_id}")
        print(f"{'─'*50}")
        
        if not args.onboarding_only:
            results[f"{account_id}_a"] = run_pipeline_a(account_id)
        
        if not args.demo_only:
            results[f"{account_id}_b"] = run_pipeline_b(account_id)
    
    generate_summary_report(accounts, results)
    log.info("Pipeline run complete. See outputs/ directory for results.")


if __name__ == "__main__":
    main()
