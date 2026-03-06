# Clara Answers – Automated Onboarding Pipeline

> Converts demo call transcripts → structured agent configs → onboarding updates → v2 Retell agent specs. Zero cost. Fully automated.

## Architecture

```
transcripts/
  demo/          → Pipeline A → outputs/accounts/<id>/v1/
  onboarding/    → Pipeline B → outputs/accounts/<id>/v2/ + changelog/
```

```
[Transcript]
     ↓
[LLM Extraction] (Groq - free tier, llama3-70b)
     ↓
[Account Memo JSON]  ← structured operational data
     ↓
[Prompt Generator]   ← builds Clara system prompt
     ↓
[Retell Agent Spec]  ← v1 (demo) or v2 (onboarding)
     ↓
[Changelog]          ← diff between v1 and v2
```

## Setup (5 minutes)

### 1. Get Free Groq API Key
- Go to https://console.groq.com
- Sign up (free, no credit card)
- Create an API key
- Copy it

### 2. Clone & Install
```bash
git clone <your-repo-url>
cd clara-pipeline
pip install -r requirements.txt
```

### 3. Set API Key
```bash
# Mac/Linux:
export GROQ_API_KEY=your_key_here

# Windows:
set GROQ_API_KEY=your_key_here
```

### 4. Run the Pipeline
```bash
# Full pipeline (all 10 accounts, both v1 and v2):
python scripts/run_all.py

# Only generate v1 from demo calls:
python scripts/run_all.py --demo-only

# Only generate v2 from onboarding:
python scripts/run_all.py --onboarding-only

# Process one specific account:
python scripts/run_all.py --account ACC001

# Force reprocess (ignore existing outputs):
python scripts/run_all.py --force --account ACC001
```

## Output Structure

```
outputs/
  accounts/
    ACC001/
      v1/
        memo.json          ← extracted from demo call
        agent_spec.json    ← Retell agent config v1
        system_prompt.txt  ← human-readable Clara prompt
      v2/
        memo.json          ← updated after onboarding
        agent_spec.json    ← Retell agent config v2
        system_prompt.txt  ← updated Clara prompt
        onboarding_extract.json  ← raw onboarding extraction
    ACC002/ ...
  batch_summary.json       ← run summary for all accounts
changelog/
  ACC001_changes.json      ← structured diff v1→v2
  ACC001_changes.md        ← human-readable changelog
pipeline.log               ← full run log
```

## Plugging In Your Own Data

### If you have transcripts (TXT files):
Place them in:
- `transcripts/demo/ACC001_demo.txt`
- `transcripts/onboarding/ACC001_onboarding.txt`

Filename format: `<ACCOUNT_ID>_demo.txt` or `<ACCOUNT_ID>_onboarding.txt`

### If you have audio recordings:
Transcribe first using Whisper (free, runs locally):
```bash
pip install openai-whisper
whisper your_audio.mp3 --model base --output_format txt
# Then rename output to ACC001_demo.txt and place in transcripts/demo/
```

## Retell Setup

### If Retell free tier allows API access:
- Get API key from https://www.retellai.com
- The `agent_spec.json` matches Retell's agent configuration schema
- Use Retell's Create Agent API with the `system_prompt` field

### If Retell requires payment for API:
Manual import steps:
1. Open `outputs/accounts/<id>/v2/system_prompt.txt`
2. Go to Retell Dashboard → Create Agent
3. Paste the system prompt into the "Agent Prompt" field
4. Set voice, timezone, and phone number per `key_variables` in `agent_spec.json`
5. Save agent

## Key Design Decisions

### No hallucination
- LLM is prompted to extract ONLY explicitly stated information
- Missing fields go into `questions_or_unknowns`, never silently assumed

### Idempotent
- Running twice doesn't overwrite or duplicate outputs
- Use `--force` flag to intentionally reprocess

### Version-controlled
- v1 (demo) is never overwritten when v2 is created
- Changelog tracks every field change with reason

### Safe merging
- `None` values from onboarding do NOT overwrite existing v1 values
- Empty lists in onboarding do NOT overwrite existing v1 lists
- Business hours `confirmed: true` is set automatically after onboarding

## Known Limitations

- Groq free tier has rate limits (~30 requests/min) — pipeline handles this gracefully with one request per account
- If Groq API is down, pipeline fails loudly (not silently)
- Audio transcription requires local Whisper setup (not included in pipeline)
- Retell API integration requires paid tier — mock JSON output provided instead

## What I'd Improve with Production Access

- **Retell API integration**: Full programmatic agent creation with real-time status
- **Webhook triggers**: Auto-run pipeline when new recording is uploaded
- **Conflict resolution UI**: Human-in-the-loop for flagged unknowns
- **Multi-language support**: Non-English caller handling
- **Call simulation**: Test generated prompts against synthetic calls before deploy
- **Asana/task tracker integration**: Auto-create onboarding tasks per account

## Tech Stack

| Component | Tool | Cost |
|-----------|------|------|
| LLM Extraction | Groq (llama3-70b) | Free |
| Orchestration | Python scripts | Free |
| Storage | JSON files + GitHub | Free |
| Dashboard | HTML/JS (static) | Free |
| Transcription | Whisper (optional) | Free |
| Total | | $0 |
