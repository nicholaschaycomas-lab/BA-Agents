# Your AI Workspace (the Sandbox)

Your **AI Workspace** is one folder that holds everything you want the AI to
work with. The AI is only ever pointed at this folder. Nothing else on your
computer is shared.

We put it **inside your union OneDrive**, so that:
- it's backed up automatically,
- Power Automate can drop your emails into it from the cloud, and
- it shows up on your laptop like a normal folder.

---

## Step 1. Find your OneDrive folder

[COLLAPSIBLE: Windows]
1. Open **File Explorer** (the folder icon on the taskbar, or press
   **Windows key + E**).
2. In the left sidebar, look for **OneDrive – [Your Local's Name]** (the
   blue cloud icon). Click it.
3. Not there? Click the **Start** button, type **OneDrive**, open it, and
   sign in with your **union** email.
[/COLLAPSIBLE]

[COLLAPSIBLE: Mac]
1. Open **Finder**.
2. In the left sidebar under **Locations**, click **OneDrive – [Your
   Local's Name]**.
3. Not there? Install **OneDrive** from the Mac App Store, open it, and sign
   in with your **union** email.
[/COLLAPSIBLE]

## Step 2. Create the folders

Inside your OneDrive folder, create this structure. **Right-click → New →
Folder** on Windows, or **right-click → New Folder** on Mac. Spelling
matters for the Power Automate flow, so match it exactly:

```
AI-Workspace
├── raw
│   ├── email
│   │   ├── inbox
│   │   └── sent
│   ├── texts
│   ├── calls
│   ├── documents
│   └── notes
└── wiki
```

- **raw:** your original sources. You (and your automations) add files
  here. The AI reads them but never changes them.
- **wiki:** the organized notes the AI writes for you (see the LLM Wiki
  prompt).

> **Shortcut:** you can skip this step and paste any prompt from the Prompt
> Library. The AI will offer to create any missing folders for you.

## Step 3. Keep it on your computer

So the AI can always read the files, keep this folder downloaded:
right-click **AI-Workspace** → **Always keep on this device**.

## Step 4. Point your AI at it

- **Claude Cowork:** choose **AI-Workspace** when it asks for a folder.
- **Claude Code:** open the AI-Workspace folder, then start Claude Code there.
- **ChatGPT Codex:** choose **AI-Workspace** as the project/folder.

Always choose **AI-Workspace** itself. Don't pick your whole OneDrive or
Documents folder.

## Ground rules for your sandbox

- ✅ Put in: union emails, texts, call logs, contracts/CBAs, bylaws,
  grievance documents, meeting notes.
- ❌ Keep out: anything your local's policy forbids, member medical
  records, Social Security numbers, passwords, personal or family files.
- 🔒 Don't share the AI-Workspace folder with anyone else in OneDrive.
- 🧯 The AI should never delete anything in `raw`. If it ever asks to, say
  **no**.

[BUTTON: Next: Auto-Save Your Emails → Auto-Save Your Emails page]
