# Set Up Claude

Claude is an AI assistant made by Anthropic. For our purposes, the most
useful part is **Cowork**: a mode in the Claude desktop app where Claude can
work with the files in a folder you choose (read them, organize them,
create new ones), asking your permission along the way.

> App screens change often. If something looks a bit different from these
> steps, look for the closest match, or ask Claude itself: *"I'm trying to
> find X in the Claude app. Where is it?"*

---

## Step 1. Create an account on a paid plan (required)

> ⚠️ **Paid plans only.** Don't use Claude's free plan for union work, not
> even to try it out. (See **Before You Start**.)

1. **First, ask your local** whether it has a Claude **Team** or
   **Enterprise** plan. If it does, ask to be added. That's the best option.
2. Otherwise, go to **claude.ai**, sign up with your **union email
   address**, and **subscribe to a paid plan (Pro or higher)** *before*
   you use it for anything. Cowork and Claude Code also require a paid plan.
3. Confirm it worked: **Settings → Billing** should show *Pro*, *Max*,
   *Team*, or *Enterprise*.

[BUTTON: Go to claude.ai → https://claude.ai]

## Step 2. Download and install the desktop app

1. Go to **claude.ai/download**.
2. Choose **Windows** or **Mac** and download.
3. Run the installer:
   - **Windows:** open the downloaded file and follow the prompts.
   - **Mac:** open the downloaded file and drag **Claude** into
     **Applications**.
4. Open Claude and sign in.

[BUTTON: Download Claude → https://claude.ai/download]

> **Can't install?** If your laptop blocks installs, ask your local's IT
> contact. Until then, you can use claude.ai in your web browser for chat
> (signed in to your **paid** account), but it won't be able to work with
> files on your computer.

## Step 3. Turn off training on your data

1. In Claude, click your **name/initials** (bottom-left) → **Settings**.
2. Go to **Privacy**.
3. Turn **off** *Help improve Claude*.

[SCREENSHOT: Claude Settings → Privacy toggle]

## Step 4. Open Cowork and point it at your AI Workspace

*(If you haven't created your AI Workspace folder yet, do the **Your AI
Workspace** page first, then come back.)*

1. At the top of the Claude desktop app, switch from **Chat** to
   **Cowork**.
2. When asked which folder Claude can work in, choose your **AI-Workspace**
   folder. **Only** that folder, not your whole Documents or OneDrive.
3. Keep the default permission settings, where Claude **asks before** making
   changes. Read each request before you click *Allow*.

[SCREENSHOT: Cowork tab and folder picker]

## Step 5. Test it

Paste this into Cowork:

> I'm new to this and not technical. Please look at my AI-Workspace folder
> and tell me, in plain English, what's in it. Don't change anything.

If Claude describes your folder, you're set. Head to the **Prompt Library**.

---

[COLLAPSIBLE]
### Optional: Claude Code (for the more adventurous)

**Claude Code** is a more powerful version of Claude built for working with
files and running commands. It's what I use for the heavier automation. You
don't need it to use this site, since Cowork handles everything here.

- **Easiest:** in the Claude desktop app, open the **Code** tab and choose
  your AI-Workspace folder.
- **Terminal version:** see the official install page:
  **code.claude.com/docs**.
  - Mac (in the Terminal app): `curl -fsSL https://claude.ai/install.sh | bash`
  - Windows (in PowerShell): `irm https://claude.ai/install.ps1 | iex`
  - Then open your AI-Workspace folder in the terminal and type `claude`.

**Stay safe in Claude Code:**
- Always start it **inside your AI-Workspace folder**.
- Leave the default mode on, where it **asks permission** before editing files or
  running commands. Don't turn on "bypass permissions" or "skip
  permissions" modes.
- Claude Code reads a file called `CLAUDE.md` in your folder for its
  instructions. The **LLM Wiki** prompt creates one for you.
[/COLLAPSIBLE]

[BUTTON: Next: Your AI Workspace → Your AI Workspace page]
