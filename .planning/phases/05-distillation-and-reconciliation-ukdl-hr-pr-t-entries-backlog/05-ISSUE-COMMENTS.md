# Phase 5 issue comments: drafts and Owner commands

STATE: NOT-POSTED

Two comment drafts exist for issues 26 and 15. Nothing has been posted and no issue has been closed, edited or labelled. The command line client for the hosting service is not installed on this host and the repository slug is not recorded in the repository, so both commands below carry a placeholder the Owner replaces. Each draft states the counts of the dispositions table in the epic file and says plainly that the epic is not complete.

FLAGS-CONFIRMED gh no (UNVERIFIED: the client is not installed here, so the flags --repo and --body-file are taken from its documented interface and were not run on this host)

Identity of the two issues: IDENTITY=UNKNOWN. Their titles and bodies are not readable from this repository, so the drafts report the reconciliation outcome only and make no statement about what either issue asks for.

Run each command from the repository root, after replacing the slug. Each command adds one comment and changes nothing else.

OWNER-CMD issue-26 gh issue comment 26 --repo <OWNER/REPO> --body-file .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-26-COMMENT.md  # writes: one new comment on issue 26 of the named repository on the hosting service; expects: the command prints the address of the new comment and the issue stays in the state it was in
OWNER-CMD issue-15 gh issue comment 15 --repo <OWNER/REPO> --body-file .planning/phases/05-distillation-and-reconciliation-ukdl-hr-pr-t-entries-backlog/05-ISSUE-15-COMMENT.md  # writes: one new comment on issue 15 of the named repository on the hosting service; expects: the command prints the address of the new comment and the issue stays in the state it was in

Whether either issue is later closed is an Owner decision taken on evidence outside this file. These drafts are not evidence for it.
