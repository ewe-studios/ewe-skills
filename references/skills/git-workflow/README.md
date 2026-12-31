# Publish one verified change

Use Git Workflow when a change passes its workbench checks and needs to reach a remote branch.
Only the [main agent](../letsagent/agents/main-agent.md) publishes the change.
[Workers](../letsagent/agents/worker-agent.md) hand over their files, check results and blockers.
Supply the branch, the files for this change and the check results.
Identify any unrelated edits that must stay local.

> Use Git Workflow to publish the verified search fix on my feature branch. Leave my editor settings untouched.

## Main agent delivery

1. Confirm the branch and inspect the changes. Create a feature branch if the checkout uses the default branch.
2. Check the [verification evidence](../systemic-verification/code-verification/README.md).
3. Stage only this change and its records. Review the staged files.
4. Write a subject of at most 50 characters. Explain the change and its reason in the body.
5. Commit the change and push the branch. Check the remote branch and report the commit identifier.

If [letsagent](../letsagent/README.md) manages the session, the main agent includes pending workbench and agent records.
Keep nested worktrees outside the parent commit.

If the push fails, report the cause and preserve the local commit. Never rewrite a shared branch.
The [skill instructions](SKILL.md) cover conflicts and corrections.
