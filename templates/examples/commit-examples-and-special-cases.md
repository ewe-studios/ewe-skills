# Commit Message Examples and Special Cases

Only the [main agent](../../ewe-skills/skills/letsagent/agents/main-agent.md) runs these delivery examples.
Workers report the files, results and open questions to the main agent.
Follow [Git Workflow](../../ewe-skills/skills/git-workflow/SKILL.md) to include both record directories and verify the remote branch.

---

## Commit Message Examples

### Good Example: Feature Addition with Verification

```bash
git add src/middleware/auth.js
git commit -m "$(cat <<'EOF'
Add authentication middleware for API routes

Implemented JWT-based authentication middleware to secure API
endpoints. This middleware validates JWT tokens and attaches
user information to the request object.

Changes made:
- Created auth.js middleware with token validation
- Added JWT verification using jsonwebtoken library
- Implemented error handling for invalid/expired tokens
- Wrote comprehensive test suite

All JavaScript checks pass
- Format: PASS (prettier)
- Lint: PASS (eslint, 0 warnings)
- Tests: 12/12 PASS
- Build: PASS
EOF
)"
git push
```

---

## Bad Practice Examples ❌

### Example 1: Batching multiple unrelated changes

```bash
# Made changes to auth.js, user-validator.js, and README.md
git add .
git commit -m "Updated files"
git push

❌ Multiple unrelated changes in one commit
❌ Non-descriptive commit message
❌ No detailed explanation
```

### Example 2: Committing incomplete work

```bash
# Started implementing feature, only 30% done
git add partial-implementation.js
git commit -m "Add user feature"
git push

❌ Task/feature not complete
❌ Verification not run
❌ Breaks atomicity principle
```

### Example 3: Asking for approval

```bash
git add src/feature.js
git commit -m "Add feature"
# Agent asks: "Should I push this to remote?"

❌ Never ask for approval to push
❌ Push should be automatic after commit
```

### Example 4: Not pushing automatically

```bash
git add src/feature.js
git commit -m "Add feature"
git status
# Agent stops here without pushing

❌ Must automatically push after commit
❌ Workflow is incomplete without push
```

### Example 5: Using force push

```bash
git add src/feature.js
git commit -m "Add feature"
git push --force

❌ Force push is absolutely forbidden
❌ Destructive operation violates safety requirements
```

### Example 6: Committing code without verification (CRITICAL VIOLATION)

```bash
# The main agent skips the verification review
git add src/payment/processor.js
git commit -m "$(cat <<'EOF'
Add payment processing module

Implemented payment processing with Stripe integration.

Changes made:
- Created PaymentProcessor class
- Added Stripe API integration
- Implemented error handling
EOF
)"
git push

❌ CRITICAL VIOLATION: Code committed without verification
❌ No verification agent was delegated to
❌ Tests might be failing
❌ Code might not compile
❌ This violates the code verification skill (ZERO TOLERANCE)
```

---

## Special Cases Reference

### Merge Conflicts

If `git push` fails due to merge conflicts:

```bash
git push
# Error: Updates were rejected because remote contains work...

# Proper resolution:
git pull              # Pull remote changes
# Resolve conflicts if any
git add [files]       # Stage resolved files
git commit -m "..."   # Commit merge resolution (if needed)
git status            # Verify
git push              # Push again (automatic)
```

**Never use `--force` to override conflicts.**

### Branch Protection Rules

If remote has branch protection requiring reviews:

```bash
git push
# Error: Protected branch requires review...

# This is expected behavior
# Agent should report: "Changes committed and push attempted.
# Remote branch requires pull request review per repository settings."
```

**Do not attempt to bypass branch protection rules.**

### First Push to New Branch

```bash
git checkout -b new-feature-branch
# Make changes
git add [files]
git commit -m "..."
git status
git push -u origin new-feature-branch  # Use -u for first push to new branch
```

**The `-u` flag is allowed for setting upstream branch.**

### Network Issues

If `git push` fails due to network issues:

```bash
git push
# Error: Could not resolve host / Connection timeout

# Agent should:
# 1. Report the network error to user
# 2. Note that changes are committed locally and safe
# 3. Do not retry indefinitely
# 4. Do not use --force
```

---

## Main agent delivery scenarios

### A worker reports completion

The [worker](../../ewe-skills/skills/letsagent/agents/worker-agent.md) reports changed files, test results and the next action.
A supervising worker collects its children's reports before sending its own.

1. The main agent checks the changes against the assignment and reviews independent verification.
2. It returns any gap to the responsible worker.
3. After acceptance, it includes pending changes from `.workbenches/` and `.agentbench/` with the project files.
4. It excludes nested checkouts and unrelated edits.
5. It commits and pushes the change. It verifies the remote commit and file list.

### A worker leaves unfinished work

On a normal stop, the main agent resolves blockers with the owner before closing the workbench.
On an explicit destroy request, each worker saves a handover and identifies unfinished files and checks.
The main agent preserves the work remotely and records its incomplete status.

### Delivery fails

The main agent preserves local changes and identifies the cause.
It corrects the cause when possible, retries the push and verifies the remote branch.
If delivery remains blocked, it reports the failure and keeps the affected checkout.
