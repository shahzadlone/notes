# GitHub token permissions for coding agents

**[Open the prefilled GitHub token form](https://github.com/settings/personal-access-tokens/new?name=Repo+agent&expires_in=30&actions=write&contents=write&deployments=write&discussions=write&issues=write&merge_queues=write&metadata=read&pages=write&pull_requests=write&repository_creation=write&workflows=write&description=%7C+Actions+%7C+Read+and+write+%7C%0A%7C+Contents+%7C+Read+and+write+%7C%0A%7C+Deployments+%7C+Read+and+write+%7C%0A%7C+Discussions+%7C+Read+and+write+%7C%0A%7C+Issues+%7C+Read+and+write+%7C%0A%7C+Merge+queues+%7C+Read+and+write+%7C%0A%7C+Metadata+%7C+Read+%7C%0A%7C+Pages+%7C+Read+and+write+%7C%0A%7C+Pull+requests+%7C+Read+and+write+%7C%0A%7C+Repository+creation+%7C+Read+and+write+%7C%0A%7C+Workflows+%7C+Write+%7C)**

This reusable link contains **no secret**. It opens a fine-grained personal access token form with a 30-day expiration and the repository permissions below. Opening it does not create a token.

## Token description

The link above includes this description. For a token you create manually, copy the block into **Description**. The text is a label; the form’s permission settings grant access.

```text
| Actions | Read and write |
| Contents | Read and write |
| Deployments | Read and write |
| Discussions | Read and write |
| Issues | Read and write |
| Merge queues | Read and write |
| Metadata | Read |
| Pages | Read and write |
| Pull requests | Read and write |
| Repository creation | Read and write |
| Workflows | Write |
```

## Repository permissions

| Permission | Access | What the agent can do |
| --- | --- | --- |
| Issues | Read and write | Create and manage issues, read other people’s comments, and reply. |
| Pull requests | Read and write | Open and update PRs, read discussions, comment on individual lines, approve other authors’ PRs, and request changes. |
| Contents | Read and write | Push commits to writable branches, merge eligible PRs, create tags, and publish GitHub Releases and release assets. Does not grant write access to someone else’s fork. |
| Actions | Read and write | View GitHub Actions runs and logs, and rerun failed jobs. Also permits canceling runs; GitHub has no rerun-only permission. |
| Workflows | Write | Edit files under `.github/workflows/`. Not needed just to rerun CI. |
| Deployments | Read and write | View and create deployments and report their status. Environment protection rules still apply. |
| Discussions | Read and write | Read, post, reply to, and moderate repository Discussions where enabled. |
| Merge queues | Read and write | Work with merge queues where enabled. Required checks and reviews still apply. |
| Metadata | Read | Read basic repository information. GitHub includes this automatically and does not offer write access. |
| Pages | Read and write | View and manage the repository’s GitHub Pages site and request builds. |
| Repository creation | Read and write | [Create repositories under the selected owner](https://github.blog/changelog/2026-10-13-github-app-improvements-for-least-privilege-and-management/) without granting Administration access to delete or transfer them. |

## Before generating

1. Select the **Resource owner** (your account or one organization), then **Only select repositories**. Create a separate token for each owner. Organization tokens may require approval.
2. For an organization’s Projects boards, add **Organization permissions → Projects → Read and write** only if needed. This permission is not limited to the selected repositories.
3. Leave **Administration, Secrets, Webhooks, Members**, and unlisted permissions off. Store the generated token in a secret manager, **not in this file**.

The agent acts as **you**: it cannot approve a PR you authored, including one it opened with this token. Protect the default branch, release tags, and workflow changes with independent review; don’t grant bypass rights.

## What needs separate access

| Task | Use instead |
| --- | --- |
| Annotated external CI check runs | The CI provider’s GitHub App, or a dedicated App with **Checks: Read and write**. [Checks API](https://docs.github.com/en/rest/checks/runs#create-a-check-run) |
| Personal Projects boards | A separate short-lived classic token with `project` scope for board operations. [Projects authentication](https://docs.github.com/en/issues/planning-and-tracking-with-projects/automating-your-project/using-the-api-to-manage-projects#authentication) |
| Publish to GitHub Packages | A release workflow’s temporary `GITHUB_TOKEN` with `packages: write` on the publish job. [Package permissions](https://docs.github.com/en/packages/learn-github-packages/about-permissions-for-github-packages) |
| Publish to npmjs.org | Configure npm trusted publishing for the exact release workflow; grant its publish job `id-token: write`. [npm trusted publishing](https://docs.npmjs.com/trusted-publishers/) |
| Organization where you’re only an outside collaborator | Ask the owner about membership or an approved GitHub App. Repo write access alone is not organization membership. [Fine-grained token limitations](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#fine-grained-personal-access-tokens-limitations) |
