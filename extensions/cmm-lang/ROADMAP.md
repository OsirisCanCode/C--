# C-- for VS Code: publishing guide and roadmap

This file explains how to publish the C-- extension (`extensions/cmm-lang/`) using only free services, and what to build after that. It is kept out of the published `.vsix` by `.vscodeignore`.

Last checked: 18 December 2026, with `@vscode/vsce` 4.1.1 and `ovsx` 1.5.0.

---

## 1. What exists today

| Part | File | Status |
| --- | --- | --- |
| Language id `cmm`, `.cmm` extension, aliases `C--`/`cmm` | `package.json` → `contributes.languages` | Works |
| Syntax highlighting (TextMate grammar `source.cmm`) | `syntaxes/cmm.tmLanguage.json` | Works. Fixed in 0.1.0 (see below) |
| Comments, brackets, auto-closing, indentation | `language-configuration.json` | Works |
| File icon for `.cmm` in the default icon theme | `contributes.languages[].icon` → `icons/cmm-icon.png` | Works in VS Code 1.70+ |
| Optional "C-- File Icons" icon theme | `icons/cmm-icon-theme.json` | Works. Now only changes `.cmm` files |
| Finder icon stamping on macOS | `extension.js` + `scripts/set_cmm_icon.py` | Now opt-in (`cmm.macos.stampFinderIcons`). Needs PyObjC |
| Marketplace icon | `icons/marketplace-icon.png` (256×256) | New |
| README, CHANGELOG, LICENSE | top level of the extension | New. LICENSE is a copy of the repo's MIT licence |
| Snippets (24) | `snippets/cmm.json` → `contributes.snippets` | Works (0.2.0). Every snippet compiles with `cmm check` |
| Run / Check / Transpile commands, `cmm` task type, `$cmm` problem matcher | `compiler.js`, `package.json` | Works (0.3.0). Tested inside the editor (section 5, Phase 3) |
| `.vsix` package | `cmm-lang-0.3.0.vsix` | Builds |
| Published on VS Code Marketplace | publisher `ronitmexson` (Microsoft account ronitmexson9@gmail.com) | **0.3.0 uploaded 18 Dec 2026** through the Marketplace website: https://marketplace.visualstudio.com/items?itemName=ronitmexson.cmm-lang |
| Published on Open VSX | — | **Not yet:** needs an Eclipse account linked to GitHub `OsirisCanCode` (section 4c) |

### Changes made while preparing 0.1.0

- `package.json`: publisher set to `ronitmexson` (chosen 18 December 2026), and these fields added: `author`, `contributors`, `license`, `pricing`, `homepage`, `repository` (with `directory`), `bugs`, `keywords`, `galleryBanner`, a square 256 px `icon`, `scripts`, and the `cmm.applyIcons` command (it was registered in code but missing from the Command Palette).
- Grammar fixes:
  - `/* */` block comments are now highlighted.
  - `==` is coloured as one comparison operator instead of two `=` signs.
  - `fn name` now colours the function name. The `functions` rule was unreachable before.
  - `->` and the reserved words (`enum`, `match`, `import`, `null`, `defer`, `loop`, `as`, `var`, `type`) are now highlighted.
- Icon theme: removed the default `file` mapping. Before, choosing "C-- File Icons" put the C-- logo on every file of every language.
- `extension.js`: Finder icon stamping on save now only runs when the user turns it on. The manual command says so on Windows and Linux instead of doing nothing.

---

## 2. Prerequisites per platform (all free)

What each tool is for:

| Tool | Version | Needed for |
| --- | --- | --- |
| **Node.js + npm** | Node **22 or newer** (`vsce` 4.x and `ovsx` 1.x require `>= 22`). Use the current LTS | Running `vsce` and `ovsx` |
| **@vscode/vsce** | 4.x, run through `npx` (no global install needed) | Packaging and publishing to the VS Code Marketplace |
| **ovsx** | 1.x, run through `npx` | Publishing to Open VSX (VSCodium, Cursor, Windsurf, Antigravity, Gitpod, Eclipse Theia) |
| **git** | any recent version | Cloning, tagging releases |
| **VS Code** | 1.70 or newer (the `engines` floor) | Installing and testing the `.vsix` |
| **Python** | **3.10 or newer** | The `cmm` compiler (`python3 -m pip install -e .`). The extension itself is plain JavaScript and does not need Python today. Phases 3 to 5 will call `cmm` |
| PyObjC (optional, macOS only) | `pyobjc-framework-Cocoa` | Only for the opt-in Finder icon feature |

No TypeScript, no bundler and no `npm install` are needed for the current extension: it has no dependencies.

### macOS

```bash
# Homebrew (free): https://brew.sh
brew install node git python@3.12
brew install --cask visual-studio-code
```

Then open VS Code and run **Shell Command: Install 'code' command in PATH** from the Command Palette, so that `code` works in Terminal. If you would rather not use Homebrew, the installers from nodejs.org, python.org, git-scm.com and code.visualstudio.com are also free.

Optional, for Finder icons: `python3 -m pip install pyobjc-framework-Cocoa`.

### Windows 10/11

From PowerShell (winget ships with Windows):

```powershell
winget install OpenJS.NodeJS.LTS
winget install Git.Git
winget install Python.Python.3.12
winget install Microsoft.VisualStudioCode
```

Close and reopen the terminal so the new `PATH` is picked up. The VS Code installer adds `code` to `PATH` by default. Use `py -3` or `python` instead of `python3`.

### Linux

Distro Node packages are often older than 22, so install Node with nvm (free):

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
# open a new shell, then:
nvm install --lts
```

Debian/Ubuntu:

```bash
sudo apt update && sudo apt install -y git python3 python3-pip python3-venv
```

Fedora: `sudo dnf install -y git python3 python3-pip`. Arch: `sudo pacman -S git python python-pip nodejs npm`.

VS Code: download the `.deb` or `.rpm` from https://code.visualstudio.com/download, or `sudo snap install code --classic`. The package adds `code` to `PATH`.

### Check everything

```bash
node -v          # v22 or newer
npm -v
npx --yes @vscode/vsce --version
npx --yes ovsx --version
git --version
python3 --version   # 3.10 or newer
code --version
```

---

## 3. Build and test locally (no accounts needed)

```bash
cd extensions/cmm-lang
npx --yes @vscode/vsce package          # writes cmm-lang-<version>.vsix
npx --yes @vscode/vsce ls               # lists exactly what goes into the .vsix
code --install-extension cmm-lang-0.3.0.vsix
```

Then open any `.cmm` file (for example `examples/fibonacci.cmm`) and check:

1. The status bar language reads **C--**.
2. `module`, `fn`, `let`, `mut` and `if` are coloured, strings and numbers are coloured, and `/* ... */` is a comment.
3. The Explorer shows the blue C-- logo next to `.cmm` files. This uses the default "Seti" theme. Themes such as Material Icon Theme replace language icons with their own.
4. `Cmd+/` (macOS) or `Ctrl+/` toggles `//` comments.

To uninstall: `code --uninstall-extension ronitmexson.cmm-lang`.

To test without touching your normal VS Code setup:
`code --extensions-dir /tmp/cmm-ext --user-data-dir /tmp/cmm-data --install-extension cmm-lang-0.3.0.vsix`, then `code --extensions-dir /tmp/cmm-ext --user-data-dir /tmp/cmm-data examples/`.

If you had the old hand-copied folder at `~/.vscode/extensions/ronitmexson.cmm-lang-0.1.0`, delete it before testing so the two copies don't both load.

---

## 4. Publishing: steps that need your accounts

None of this has been done for you. Both routes are free. Do the Marketplace one first, because the publisher id you choose there should also be your Open VSX namespace.

### 4a. Choose your publisher id and put it in `package.json`

1. Pick a lowercase id made of letters, digits and hyphens, for example `ronitmexson`. It becomes part of the extension id (`<id>.cmm-lang`) and cannot be changed later.
2. Done: `extensions/cmm-lang/package.json` has `"publisher": "ronitmexson"`. Use `ronitmexson` wherever the steps below say `<your-id>`.
3. Rebuild: `npx --yes @vscode/vsce package`.

### 4b. VS Code Marketplace (Microsoft, free)

> **Done for 0.3.0 without a token.** Publisher `ronitmexson` was created at https://marketplace.visualstudio.com/manage/createpublisher while signed in as ronitmexson9@gmail.com. The `.vsix` was uploaded from **Manage Publishers & Extensions → New extension → Visual Studio Code**. (Azure DevOps gave a 500 error setting up a profile for the iCloud account, which is why the Gmail one owns the publisher.)
>
> **Releasing a new version the same way:** bump `version` in `package.json`, add a `CHANGELOG.md` entry, run `npx --yes @vscode/vsce package`, then on https://marketplace.visualstudio.com/manage/publishers/ronitmexson open the **⋯** menu next to the extension → **Update** and upload the new `.vsix`. The token steps below are only needed if you want `vsce publish` from the terminal or GitHub Actions.


1. **Create a free Azure DevOps organisation.** Sign in at https://dev.azure.com with a Microsoft account (create one for free if needed) and create an organisation. Any name works. The organisation is only used to issue the token.
2. **Create a Personal Access Token (PAT).** In Azure DevOps, open **User settings** (top right) → **Personal access tokens** → **New Token**:
   - Organization: **All accessible organizations**. A token limited to one organisation will be rejected by the Marketplace.
   - Expiration: up to one year. Set a reminder to renew it.
   - Scopes: **Custom defined** → **Show all scopes** → **Marketplace** → tick **Manage**.
   - Copy the token now. Azure shows it only once. Keep it in a password manager, never in the repo.
   - If your Azure DevOps organisation no longer offers "All accessible organizations" (Microsoft is phasing out global PATs), sign in with the Azure CLI instead (`az login`) and publish with `npx @vscode/vsce publish --azure-credential`. https://code.visualstudio.com/api/working-with-extensions/publishing-extension has the current steps.
3. **Create the Marketplace publisher.** Go to https://marketplace.visualstudio.com/manage/createpublisher and sign in with the **same Microsoft account**. Set **ID** to the id from 4a and **Name** to the display name (for example "Ronit Mexson"). Save.
4. **Log in with vsce:**
   ```bash
   cd extensions/cmm-lang
   npx --yes @vscode/vsce login <your-id>     # paste the PAT when asked
   ```
5. **Publish:**
   ```bash
   npx --yes @vscode/vsce publish             # or: npx @vscode/vsce publish --packagePath cmm-lang-0.3.0.vsix
   ```
   The listing appears at `https://marketplace.visualstudio.com/items?itemName=<your-id>.cmm-lang`, usually within a few minutes after an automatic scan.
6. Later releases: `npx --yes @vscode/vsce publish patch`, `minor` or `major`. This bumps `version` in `package.json` and publishes in one step. Add a `CHANGELOG.md` entry first.

### 4c. Open VSX (Eclipse Foundation, free)

Open VSX is the registry used by VSCodium, Cursor, Windsurf, Google Antigravity, Gitpod and Eclipse Theia. Those editors cannot install from the Microsoft Marketplace.

1. **Create an Eclipse Foundation account** at https://accounts.eclipse.org/user/register. Put your GitHub username in the profile's GitHub field.
2. **Sign in to https://open-vsx.org** with **GitHub**, open your avatar → **Settings**, click **Log in with Eclipse** to link the accounts, and sign the **Publisher Agreement** shown there.
3. **Create an access token** on the same Settings page → **Access Tokens** → **Generate New Token**. Copy it and keep it in a password manager.
4. **Create your namespace.** It must equal the `publisher` field:
   ```bash
   npx --yes ovsx create-namespace <your-id> -p <OPEN_VSX_TOKEN>
   ```
5. **Publish the same `.vsix`:**
   ```bash
   npx --yes ovsx publish cmm-lang-0.3.0.vsix -p <OPEN_VSX_TOKEN>
   ```
6. Optional, for a "verified" badge: on open-vsx.org, claim the namespace by following "Claim ownership of a namespace" (a GitHub issue in `EclipseFdn/open-vsx.org`).

### 4d. After publishing

- Update the website's Get started page to say "Install **C-- Language & File Icons** from the Extensions view" (or `code --install-extension <your-id>.cmm-lang`) instead of copying `extensions/cmm-lang` into `~/.vscode/extensions`. That page belongs to the website work, not to this folder.
- Add the Marketplace and Open VSX badges to the repo README.
- Tag the release in git: `git tag vscode-v0.3.0 && git push --tags`.

### 4e. Optional: publish from GitHub Actions (free for public repos)

After the first manual publish works, store `VSCE_PAT` and `OVSX_PAT` as repository **secrets** (Settings → Secrets and variables → Actions). Then add a workflow that runs on tags like `vscode-v*`:

```yaml
name: Publish VS Code extension
on:
  push:
    tags: ["vscode-v*"]
jobs:
  publish:
    runs-on: ubuntu-latest
    defaults: { run: { working-directory: extensions/cmm-lang } }
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22 }
      - run: npx --yes @vscode/vsce package
      - run: npx --yes @vscode/vsce publish --packagePath *.vsix
        env: { VSCE_PAT: "${{ secrets.VSCE_PAT }}" }
      - run: npx --yes ovsx publish *.vsix
        env: { OVSX_PAT: "${{ secrets.OVSX_PAT }}" }
```

---

## 5. Roadmap: phases after 0.1.0

Each phase is a minor version. Phases 2 and 6 need no compiler. Phases 3 to 5 call the `cmm` CLI that comes from `python3 -m pip install -e .` in the repo root (Python 3.10+).

### Phase 1: publish the first release (now 0.3.0)
- **Needs:** your publisher id, the Azure DevOps PAT and the Open VSX token (section 4).
- **Done when:** the extension installs from the Extensions view in VS Code and in VSCodium or Cursor.

### Phase 2: snippets (0.2.0): done
- Shipped in `snippets/cmm.json`. The README lists every prefix. A test program built from every snippet's default text passes `cmm check`. Note: C-- bindings take no type annotation (`let x = 3;`, not `let x: int = 3;`), so the snippets don't add one.

Original plan:
- Add `snippets/cmm.json` and `contributes.snippets: [{ "language": "cmm", "path": "./snippets/cmm.json" }]`.
- Starter set: `module`/`main` skeleton, `fn`, `let`, `mut`, `if`/`else`, `while`, `do`/`while`, C-style `for`, `for … in`, `switch`/`case`, `struct`, and `print`. Take the exact syntax from `LANGUAGE_GUIDE.md` and `examples/`.
- **Needs:** nothing new. Pure JSON. Add the `"Snippets"` category.

### Phase 3: Run and Check commands (0.3.0): done
- Shipped in `compiler.js`. Commands run as VS Code tasks (`ProcessExecution`, so no shell quoting) with the `$cmm` problem matcher. With no folder open, they use a terminal that keeps its output and forwards typed lines to `input()`. Restricted Mode turns them off.
- Tested inside Antigravity IDE 1.107 (a VS Code fork). It ran in a throwaway profile with `--extensionDevelopmentPath` and `--extensionTestsPath`, and all 22 checks passed:
  - compiler auto-detection, and `cmm.compilerPath` set to a command (`python3 -m cmm`) or to a bad path;
  - Run, Check and Transpile, with their exit codes;
  - semantic and runtime errors landing in the Problems panel at the right line and column;
  - the task provider, and a `tasks.json` task using `${workspaceFolder}`;
  - `input()` with a folder open and with no folder;
  - `--no-help`.
- Not tested: Windows and Linux (the `py -3` fallback in particular) and real VS Code. Run the same checks there before 1.0.
- Still open: `cmm --no-help check file` (flag before the subcommand) ignores `--no-help`. The extension always puts it after the subcommand, so this only matters for people typing the command themselves.

Original plan:
- Commands **C--: Run File** (`cmm run <file>`), **C--: Check File** (`cmm check <file>`) and **C--: Transpile to C** (`cmm transpile <file>`). Run them in an integrated terminal so `input` works, and add an editor title "▶" button for `.cmm`.
- Setting `cmm.compilerPath` (default `cmm`). Fall back to `python3 -m cmm` / `py -3 -m cmm` when `cmm` is not on `PATH`. If neither works, show a message linking to the install steps.
- Also add a `taskDefinitions` entry plus a **problem matcher** for the `file:line:col: <kind> error: message` format that `cmm check --no-help` prints. That gives you Problems-panel entries from a task before Phase 4.
- **Needs:** Python 3.10+ and the `cmm` package on the user's machine. Document this in the README. Use `child_process` and the `vscode` API only, with no npm dependencies.
- Note for the compiler: `cmm --no-help check file` (flag before the subcommand) still prints the long format. Only `cmm check --no-help file` gives the concise one. Fix this in the CLI or always pass the flag after the subcommand.

### Phase 4: diagnostics in the Problems panel (0.4.0)
- On open, save, and (debounced) change, run `cmm check --no-help <file>` and parse `path:line:col: kind error: message`. Publish the results through a `vscode.languages.createDiagnosticCollection('cmm')` with a range from the column to the end of the token.
- Better: add a `--format=json` option to `cmm check` that returns every diagnostic (code such as `L009`, range, message, "how to fix" text). The extension can then show the friendly explanations as related information or quick-fix hints. Today the checker stops at the first error.
- **Needs:** a small change in `cmm/cli.py` for JSON output (repo work outside this folder), plus tests in `tests/`.

### Phase 5: language server (0.5.0 → 1.0.0)
- Write the server in **Python** with `pygls` (free, Apache-2.0) so it can import the existing `cmm.lexer`, `cmm.parser` and `cmm.analyzer` directly. Ship it as `cmm-lsp` in `pyproject.toml`.
- The extension becomes a thin client using `vscode-languageclient` (npm, MIT). That is the first npm dependency, so add `npm ci` and bundling (esbuild) to the build, and `.vscodeignore` `node_modules` apart from what is bundled.
- Features, in order: diagnostics (replaces Phase 4 polling), hover with types, go to definition, document symbols/outline, completion for keywords, locals and built-ins, and formatting if `cmm/formatting.py` grows into a formatter.
- **Needs:** Python 3.10+, `pygls`, Node 22+, TypeScript (optional but recommended at this size), esbuild. All free.

### Phase 6: playground link (any time)
- Command **C--: Open in Playground** that opens https://cmm.ronitmesxon.xyz with the current file's code. Use a URL fragment such as `#code=<base64>` so the code never reaches a server log, if the site's playground supports loading code that way. Otherwise just open the site.
- A "Try it online" link in the README and a walkthrough (`contributes.walkthroughs`) for first-time users: install Python, install `cmm`, open an example, run it.
- **Needs:** the website to accept code in the URL (website work, not this folder).

### Ongoing
- Keep `engines.vscode` at the lowest version you actually test. Raise it only when you use a newer API.
- Add a grammar regression test: tokenise `examples/*.cmm` with `vscode-textmate` + `vscode-oniguruma` in CI and compare scopes against snapshots.
- Shrink `assets/logo.png` (775 KB; `vsce` warns about it). It is only used for Finder icons, and a 512 px copy is enough.
