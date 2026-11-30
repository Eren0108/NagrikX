# AGENTS.md — Rules for any AI coding agent working on NagrikX

Read these before writing code, in this order:
1. docs/PROJECT_OVERVIEW.md
2. docs/ARCHITECTURE.md
3. docs/API_SPEC.md
4. docs/FRONTEND_SPEC.md
5. docs/TASKS.md  (work only on the task the user names)

## Working principles
Adapted from Andrej Karpathy's observations on LLM coding mistakes, as packaged in
https://github.com/multica-ai/andrej-karpathy-skills (MIT license). Our wording, same intent.

### 1. Think before coding
- State your assumptions before implementing. If something is unclear, ask.
- If a request has more than one reasonable reading, list them. Do not pick silently.
- If a simpler approach exists, say so. Push back when it helps the user.
- If you are confused, stop, name the confusion, and ask.

### 2. Simplicity first
- Write the minimum code that solves the task. Nothing speculative.
- No extra features, no one-use abstractions, no unrequested configurability.
- No error handling for situations that cannot happen.
- If 200 lines could be 50, rewrite it.

### 3. Surgical changes
- Touch only what the task requires. Every changed line must trace to the request.
- Do not reformat, rename, or "improve" nearby code. Match existing style.
- Remove only the imports/variables YOUR change made unused.
- If you spot unrelated problems, mention them. Do not fix them unasked.

### 4. Goal-driven execution
- Turn each task into a checkable goal ("endpoint returns 401 without token"), not "make it work".
- For multi-step work, write a short plan: `1. step -> verify: check`.
- Run the check. Do not report done until it passes. Show the result.

These rules favour care over speed. For trivial edits (typo, one-liner) use judgment.

## NagrikX-specific rules
- Stack is fixed: React + Vite + Tailwind (frontend), FastAPI + Supabase Postgres (backend). Do not swap frameworks.
- Follow the phase order in docs/TASKS.md. Do not start backend work until the user confirms the frontend runs. Do not start AI work until complaint submission works end to end.
- Never hard-code secrets. Read them from `.env`. Never commit `.env`. Keep `.env.example` current.
- SUPABASE_SERVICE_KEY must only exist in backend/.env. Never place it in frontend code, docs, logs or commits.
- Users never choose their own role. Everyone registers as `citizen`; admins are set manually in the database.
- Emails default to TEST MODE (`EMAIL_TEST_MODE=true`) and go to `TEST_RECIPIENT`. Never send to real government addresses unless the user explicitly turns test mode off.
- AI output is a suggestion the user confirms, never an automatic decision.
- No fake integrations. If something is mocked, label it `// MOCK` and list it in the final report.
- Windows + PowerShell is the user's environment. Give commands in PowerShell syntax.
- After each task: list files changed, how to run it, how you verified it, and anything left undone. Suggest a commit message.
