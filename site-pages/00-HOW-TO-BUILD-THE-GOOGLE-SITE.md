# How to build the Google Site (for the site owner only)

This folder is a **build kit**. Each `0X-*.md` file is the text for one page
of the Google Site. You paste the text in, add a few buttons, and publish
with access limited to verified email addresses. This page is for you, the
site owner. Don't publish it.

Plan on about **60–90 minutes** for the first build.

---

## 1. Create the site

1. Go to **sites.google.com** and sign in with the Google account that will
   own the site.
2. Click **Blank site** (the big "+").
3. Top left, "Untitled site": name it, e.g. **AI for Union Reps: Getting
   Started**.
4. Pick a theme on the right (**Themes** tab). "Simple" or "Diplomat" read
   well.

## 2. Create the pages

Open the **Pages** tab on the right, click **+ New page** for each, in this
order:

| # | Page name in Sites | Paste text from |
|---|---|---|
| 1 | Home | `01-home.md` |
| 2 | Before You Start | `02-before-you-start.md` |
| 3 | Set Up Claude | `03-set-up-claude.md` |
| 4 | Set Up ChatGPT | `04-set-up-chatgpt.md` |
| 5 | Your AI Workspace (Sandbox) | `05-your-ai-workspace.md` |
| 6 | Auto-Save Your Emails (Power Automate) | `06-power-automate-email-export.md` |
| 7 | Prompt Library | `07-prompt-library.md` |
| 8 | Tips: Working With AI | `08-tips-working-with-ai.md` |
| 9 | Field Guide | `09-field-guide.md` |

## 3. Paste the content

Google Sites doesn't understand Markdown symbols (`#`, `**`, `-`). The
easiest way to get clean formatting:

1. Open the `.md` file on GitHub (it shows formatted), **or** open the matching
   Google Doc in the shared Drive folder (see section 5).
2. Select the formatted text, then copy it.
3. In Sites: **Insert → Text box**, click into it, and paste. Headings, bold,
   and lists usually carry over. Fix any odd spacing.

Useful Sites elements:
- **Insert → Collapsible group.** Great for long step-by-step sections
  (e.g., "Windows steps" / "Mac steps"). The pages mark good spots with
  `[COLLAPSIBLE]`.
- **Insert → Button.** For links like "Download Claude". The pages mark
  these with `[BUTTON: Label → link]`.
- **Insert → Images.** Add screenshots where pages say `[SCREENSHOT: …]`. Your
  own screenshots are best because they match what colleagues will see.
- **Insert → Divider** between major sections.

Delete the `[BUTTON…]`, `[COLLAPSIBLE]`, and `[SCREENSHOT…]` markers after
you've added the element.

## 4. Put the prompt files in Google Drive and link them

1. In Google Drive, create a folder: **AI Prompt Library**.
2. Upload the four prompt `.md` files from the `prompts/` folder (the
   `_SHARED-coworking-rules.md` file is optional; it's for editing).
3. For easy copying, also keep a **Google Doc** version of each prompt. On
   a Google Doc, colleagues can press **Ctrl+A** then **Ctrl+C** to copy it all.
4. Share the folder: right-click → **Share** → add the same people/group
   as the site, as **Viewer**.
5. On the **Prompt Library** page, add a **Button** for each prompt that
   links to its Google Doc (and optionally a second link to the `.md`
   download).

## 5. Restrict who can see the site (verified email login)

1. Top right of the editor: click the **Share with others** icon (person
   with a "+").
2. Under **Published site**, click **Manage** (or the settings next to it).
3. Set **Published site** to **Restricted**, so only people you add can visit.
   (If your organization uses Google Workspace, you can choose "Anyone in
   *your organization*" instead.)
4. Add each colleague's email address (or a Google Group) as a **viewer**.
5. Click **Publish** (top right). Choose a web address, e.g.
   `sites.google.com/view/ai-for-union-reps`.

**Important for colleagues on Microsoft 365 (Outlook) email:** a restricted
Google Site requires visitors to sign in with a **Google account tied to the
email you invited**. If someone's union email is a Microsoft address, they
can create a free Google account using that existing email: go to
**accounts.google.com/signup**, then choose "Use my current email address
instead". Put that tip in your invite email.

## 6. Invite people

Send an email like:

> Subject: AI tools guide from the training
>
> Hi all. As promised, here's the step-by-step guide for setting up
> ChatGPT and Claude, plus the copy-and-paste prompts I use:
> **[site link]**
>
> You'll need to sign in with this email address. If you don't have a
> Google account for it, create one free at accounts.google.com/signup
> ("use my current email address instead").
>
> Start with the **Before You Start** page. Two firm rules: **only use a
> paid AI account** (never free AI services) for union work, and check your
> own local's bylaws and technology policy before using AI with member
> information.

## 7. Make the GitHub repository readable (for experienced users)

The Home and Prompt Library pages link to
`https://github.com/nicholaschaycomas-lab/BA-Agents` so experienced users
can have their agents read it directly. **Right now the repository is
private**, so colleagues (and their agents) will get a "404 / not found"
page. Pick one:

- **Make it public (simplest; agents can read it without logging in).** It
  contains only guides and prompts, with no member or personal data. Keep it
  that way. On GitHub: repository **Settings → General → Danger Zone →
  Change visibility → Public**.
- **Keep it private** and invite specific people under **Settings →
  Collaborators**. Their agents will then need GitHub access to read it,
  which is harder for most people.

Also make sure the finished content is on the repository's **default
branch** (merge the working branch into `main`, or set the branch with the
content as the default), so the link opens on the right files.

## 8. Keeping it up to date

- The source of truth is the GitHub repository (`site-pages/` and
  `prompts/`). Edit there, then re-paste into Sites and re-upload to Drive.
- After editing in Sites, click **Publish** again. Changes aren't live until
  you do.
- App menus (Claude, ChatGPT, Power Automate) change often. Re-check the
  setup pages every few months and update the screenshots.
