# Publishing n8n-nodes-valorbrain

How a version gets to npm, and how the package is submitted to n8n for verification.

n8n verifies a community node only when: the package is published from GitHub Actions with an npm
provenance statement (required since 1 May 2026), the repository is public, the license is MIT, the
npm `repository.url` is the GitHub repository, `n8n-node lint` passes in strict mode, and the
package has no runtime dependency.

Version 0.1.0 was published by hand, without provenance, because npm adds a trusted publisher only
to a package that already exists. Later versions go out from the workflow, with provenance, and the
version submitted to n8n must be one of those.

## 1. The publish workflow

[`.github/workflows/n8n-publish.yml`](../.github/workflows/n8n-publish.yml) runs on tags
`n8n-v<version>`, from the `n8n/` folder: `npm ci`, `npm test`, then `npm run release`, which in
GitHub Actions runs lint, build and `npm publish` with provenance. It uses no npm token. Pull
requests get the same lint and tests from `integrations.yml`.

## 2. Trusted publisher (npm owner, once)

On npmjs.com, package `n8n-nodes-valorbrain` > Settings:

1. Trusted Publisher > GitHub Actions: organization `ValorBrain`, repository `valorbrain-harness`,
   workflow `n8n-publish.yml`, environment empty. Allow `npm publish` too: a new configuration
   allows only `npm stage publish` by default, and the workflow would stop at the last step.
2. Publishing access: **Require two-factor authentication and disallow tokens**.

The first step can also be done from a terminal with npm 11.15.0 or later, signed in as an owner
with two-factor authentication:

```bash
npm trust github n8n-nodes-valorbrain --repo ValorBrain/valorbrain-harness \
  --file n8n-publish.yml --allow-publish
```

## 3. Release a version

Bump `version` in `n8n/package.json` and `n8n/package-lock.json`, and `VERSION` in
`n8n/nodes/ValorBrain/GenericFunctions.ts` (a test checks that the package and the node match).
Merge to `main`, then tag the merge commit:

```bash
git tag n8n-v<version>
git push origin n8n-v<version>
```

Then check:

```bash
npm view n8n-nodes-valorbrain version          # the new version
npm view n8n-nodes-valorbrain repository       # ValorBrain/valorbrain-harness, directory n8n
```

The npm page must show the **Provenance** section, linking the workflow run and the commit.

Do not run `npm run release` on a laptop: outside GitHub Actions it calls release-it, which tags the
whole repository with a bare version and requires a clean `main`.

## 4. Run the n8n scanner (submitter)

```bash
npx @n8n/scan-community-package n8n-nodes-valorbrain
```

It checks the provenance, fetches the attested commit from GitHub, finds the `n8n/` folder by the
package name, and lints the source and the published files. All checks must pass. Before a publish,
`npm run scan` in `n8n/` runs the same lint offline on the folder and on the packed tarball.

## 5. Submit on the n8n Creator Portal (submitter)

1. Open https://creators.n8n.io/nodes and sign in.
2. Submit `n8n-nodes-valorbrain` with:
   - **Name**: ValorBrain
   - **npm package**: `n8n-nodes-valorbrain`
   - **Repository**: https://github.com/ValorBrain/valorbrain-harness (folder `n8n/`)
   - **Short description**: Durable memory for AI agents. Store memories, write dated documents,
     prepare context for a prompt, search and forget.
   - **Description**: ValorBrain is durable memory for AI agents and teams. The node has five
     operations on the resource Memory: Store Memory, Write Document (with the time the fact
     happened), Prepare Context (Markdown ready for a system prompt), Search (hybrid search) and
     Forget. It can be a tool of the AI Agent node. The tenant comes from the token.
   - **Categories**: Data & Storage, Development
   - **Documentation**: https://github.com/ValorBrain/valorbrain-harness/tree/main/n8n#readme and
     https://docs.valorbrain.com.br
   - **Website**: https://valorbrain.com.br
   - **Contact**: comercial@valor.digital
3. If reviewers ask for a way to test, give them a `vbm_` token of a throwaway tenant through a
   private channel. Never put a token in a public form, an issue or the repository.

## Checklist for the verification rules

| Rule | Where |
| --- | --- |
| Built with the `n8n-node` CLI, `n8n-node lint` passes in strict mode | `package.json` (`n8n.strict`), `npm run lint` |
| Name `n8n-nodes-…`, keyword `n8n-community-node-package` | `package.json` |
| MIT license | `LICENSE`, `package.json` |
| No runtime dependencies | only `devDependencies` and a peer dependency on `n8n-workflow` |
| No environment variables, no file system in the node | `nodes/`, `credentials/` use n8n's HTTP helper only |
| English only | node, credential, README |
| README with install, credential, operations, examples | `README.md`, `examples/` |
| Published from GitHub Actions with provenance | `.github/workflows/n8n-publish.yml` |
| npm repository URL is the GitHub repository | `package.json` `repository` (with `directory: n8n`) |
