Read `CLAUDE.md` and run `gh issue list --assignee Devzka --state open` to view Deva's open frontend tickets.

Follow this exact 3-tier workflow (`feat/*` -> `dev` -> `main`) for the selected ticket (or the lowest-numbered open ticket `FE-01`..`FE-07`):

1. **Read the Ticket & Figma Reference:**
   - Run `gh issue view <issue-number>` and read all implementation steps and acceptance criteria.
   - Inspect the referenced Figma screenshots inside `.figma-inspect/` before writing code.

2. **Branch Off `dev` into the Ticket's Feature Branch:**
   ```bash
   git config core.hooksPath .githooks
   git fetch origin
   git checkout dev
   git pull origin dev
   git checkout -b <feat/fe-0X-branch-name-from-ticket>
   ```

3. **Implement & Verify Locally:**
   - Write clean Next.js (App Router, TypeScript) + Tailwind CSS components that talk only to `src/lib/api.ts` and `src/lib/types.ts`.
   - Run all three verification checks before committing:
     ```bash
     npm run lint && npx next typegen && npx tsc --noEmit && npm run build
     ```

4. **Commit (NO AI Attribution) & Open PR to `dev` (Staging):**
   - **STRICT RULE:** Do NOT include `Co-Authored-By: Claude` or any `noreply@anthropic.com` line in the commit message or PR body.
   - Push the feature branch and create a PR targeting `dev` (NEVER `main`):
     ```bash
     git add .
     git commit -m "feat(fe): [FE-0X] <short summary> (Closes #<issue-number>)"
     git push -u origin <feat/fe-0X-branch-name>
     gh pr create --base dev --head <feat/fe-0X-branch-name> \
       --title "feat(fe): [FE-0X] <short summary>" \
       --body "Closes #<issue-number>"
     ```

