# Antigravity prompts for NagrikX

## Setup (do once)
1. Put `AGENTS.md` in the project root and the other files in `docs/`.
2. Optional but recommended: add the original Karpathy guidelines from
   https://github.com/multica-ai/andrej-karpathy-skills (CLAUDE.md, MIT license):
   ```powershell
   curl.exe -o KARPATHY_GUIDELINES.md https://raw.githubusercontent.com/forrestchang/andrej-karpathy-skills/main/CLAUDE.md
   ```
   (If that URL fails, open the repo and copy the CLAUDE.md text manually.)
3. If Antigravity does not pick up AGENTS.md automatically, copy it to `GEMINI.md` or paste it
   into the workspace rules, or use the prompt below, which tells the agent to read it.

## Prompt 1: start (paste this first)
```
You are working on NagrikX, a civic complaint platform ("Report. Track. Resolve.").

Before doing anything:
1. Read AGENTS.md, then everything in docs/ (PROJECT_OVERVIEW, ARCHITECTURE, API_SPEC,
   FRONTEND_SPEC, TASKS). If KARPATHY_GUIDELINES.md exists, read it too.
2. Follow the working principles in AGENTS.md strictly: think before coding and state your
   assumptions, keep it simple, make surgical changes, and verify every task.
3. Summarise in 8 lines or fewer what you understood, list any questions or ambiguities,
   and then STOP and wait for my answer.

Do not write any code in this first reply.
```

## Prompt 2: frontend (after you answer its questions)
```
Do TASKS.md Phase 1.2 and Phase 2 only (frontend with mock data). Work one task at a time
in the order listed. For each task: state a one-line plan with its verify step, implement it,
run `npm run dev` or the relevant check, and report the result before moving on.

Constraints:
- Use the stack and design direction in docs/FRONTEND_SPEC.md and the exact category/status strings
  from docs/PROJECT_OVERVIEW.md.
- Use Dhanbad mock data. Every button and link must work.
- Do not start the backend. Do not call any backend API. Do not add libraries beyond the spec.
- Do not create README or other files I did not ask for.

After each task, report: files changed, how to run, how you verified, what is left. Then stop and
wait for me to say "next".
```

## Prompt 3: backend (use only after the frontend works)
```
Do TASKS.md Phase 3, one task at a time, following docs/API_SPEC.md and docs/ARCHITECTURE.md exactly.
Do not change frontend files except `src/api.js` and the specific pages I name.
Secrets come from .env only; also create .env.example with placeholder values.
Write the acceptance checks in API_SPEC.md as real tests (pytest) and show them passing.
```

## Prompt 4: department email
```
Do TASKS.md Phase 4. Keep EMAIL_TEST_MODE=true by default. Use the department map and report.json
format from docs/ARCHITECTURE.md. Do not send any email to a real government address.
Verify by submitting a complaint with a photo and showing the stored email_status.
```

## Prompt 5: AI features
```
Do TASKS.md Phase 5, one sub-task at a time. AI output is a suggestion the user must confirm.
For 5.3, do not assume the default YOLO model detects potholes or garbage. Ask me which trained
weights file or dataset to use before writing classifier code.
```

## Prompt for every bug (reuse)
```
Bug: <describe what you expected and what happened, paste the full error>.
First write a way to reproduce it (a test or exact steps). Then make the smallest change that
fixes it. Do not refactor anything else. Show that the reproduction now passes.
```
