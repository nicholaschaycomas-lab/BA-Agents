# Auto-Save Your Emails (Power Automate)

This page sets up a **Power Automate flow** that runs in the Microsoft cloud
and, **every time an email arrives**, saves a complete copy (including
attachments) as a file in your AI Workspace:

`OneDrive → AI-Workspace → raw → email → inbox`

Set it up once and it keeps running even when your laptop is off. Plan on
**about 20 minutes.**

> **What about my old emails?** This flow only saves emails that arrive
> *after* you turn it on. To copy your existing emails, use the **"Export
> all my Outlook emails"** prompt in the Prompt Library.

---

## Before you begin

- You need your **union Microsoft 365** account (the one you use for
  Outlook). Power Automate is included with most Microsoft 365 business
  plans.
- Create your **AI-Workspace** folders first (see the **Your AI Workspace**
  page), especially `AI-Workspace/raw/email/inbox`.
- If you see a message about a **"data policy"** or **"DLP"** blocking the flow,
  your local's IT admin has restricted Power Automate. Send them this page
  and ask them to allow the *Office 365 Outlook* and *OneDrive for
  Business* connectors for you.

---

## Part 1. Create the flow

1. Go to **make.powerautomate.com** and sign in with your **union** email.
2. In the left menu, click **+ Create**.
3. Under *Start from blank*, click **Automated cloud flow**.
4. **Flow name:** `Save new emails to AI Workspace`
5. Under *Choose your flow's trigger*, search for **new email** and select
   **When a new email arrives (V3)**. It has the blue **Office 365 Outlook**
   icon.
6. Click **Create**.

[BUTTON: Open Power Automate → https://make.powerautomate.com]
[SCREENSHOT: Automated cloud flow dialog with "When a new email arrives (V3)" selected]

## Part 2. Set up the trigger (which emails)

Click the trigger box **When a new email arrives (V3)** to open its
settings:

- **Folder:** `Inbox`
- Open **Advanced parameters** (or "Show all") and set:
  - **Include Attachments:** `No`. Don't worry, attachments are still
    saved; the export step below includes them.
  - **Only with Attachments:** `No`
  - Leave **To / From / Subject Filter / Importance** empty to save
    **all** emails.

> **Only want some emails?** Put text in **Subject Filter** or an address in
> **From** to narrow it down. Most people should leave these blank.

## Part 3. Add step 1: Export the email

1. Under the trigger, click the **+** → **Add an action**.
2. Search **export email** and choose **Export email (V2)** (Office 365
   Outlook).
3. **Message Id:** click into the box, then click the **lightning bolt**
   (dynamic content) icon and choose **Message Id** from *When a new email
   arrives (V3)*.

[SCREENSHOT: Export email (V2) with Message Id filled in]

## Part 4. Add step 2: Save it to your OneDrive

1. Under *Export email (V2)*, click **+** → **Add an action**.
2. Search **create file** and choose **Create file** with the **OneDrive for
   Business** icon. (Not "OneDrive", not "SharePoint".)
3. **Folder Path:** click the folder icon and browse to
   `/AI-Workspace/raw/email/inbox`.
4. **File Name:** click into **File Name**, then click the **fx**
   (expression) icon. Paste the expression below **exactly**, then click
   **Add**. It gives each file a unique name starting with the date and
   time, so files sort in order, like `2026-11-24_093015_3f9a1c2e.eml`.
5. **File Content:** click the **lightning bolt** icon and choose the output
   of **Export email (V2)** (it's usually called **Body** or **File
   Content**).

**File Name expression (copy all of it):**

```
concat(formatDateTime(triggerOutputs()?['body/receivedDateTime'],'yyyy-MM-dd_HHmmss'),'_',substring(guid(),0,8),'.eml')
```

[SCREENSHOT: Create file action filled in]

## Part 5. Save and test

1. Click **Save** (top right). Wait for the "Your flow is ready" message.
2. Click **Test** → **Manually** → **Test**.
3. Send yourself an email from another account, or have a colleague
   email you.
4. Within a minute or two, you should see green check marks in Power
   Automate.
5. Open **File Explorer / Finder → OneDrive → AI-Workspace → raw → email →
   inbox**. You should see a new `.eml` file. Double-click it to open in
   Outlook and confirm it's the right email.

✅ **Done!** From now on, every new email in your Inbox is saved
automatically.

---

## Part 6 (recommended). Also save your Sent emails

Your replies matter just as much. Make a copy of the flow for Sent Items:

1. Go to **My flows**, then click the **⋯** next to *Save new emails to AI
   Workspace* → **Save As**.
2. Name it `Save sent emails to AI Workspace`.
3. Open the copy → **Edit**:
   - Trigger **Folder:** `Sent Items`
   - Create file **Folder Path:** `/AI-Workspace/raw/email/sent`
     (create this folder in OneDrive first).
4. **Save**, then make sure the new flow is turned **On** (copies may start
   turned **Off**).

> **Tip:** If you use Outlook rules that move emails into other folders
> *before* they reach your Inbox, those emails won't be saved. Make another
> copy of the flow for each of those folders.

> **Shared mailbox?** (e.g., `grievances@yourlocal.org`) Use the trigger
> **When a new email arrives in a shared mailbox (V2)** instead, and save
> to a different folder, e.g. `raw/email/shared-grievances`.

---

## Is it still working?

- **Quick check:** look in `AI-Workspace/raw/email/inbox` for files dated
  today.
- **Detailed check:** Power Automate → **My flows** → click the flow →
  **Run history**. Green = good, red = failed (click to see why).
- Power Automate usually **emails you** if a flow keeps failing.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Connection" error / sign-in expired | Open the flow → **Edit** → re-sign into Outlook / OneDrive when prompted. |
| Flow is blocked by a "data policy" | Your IT admin needs to allow the Outlook + OneDrive for Business connectors. |
| File saved but empty / won't open | Make sure **File Content** uses the output from *Export email (V2)*, not the email *Body* from the trigger. |
| Nothing appears in the folder | Check the **Folder Path** is in *OneDrive for Business*, and that OneDrive is syncing on your laptop (cloud icon in the taskbar/menu bar). |
| Expression error in File Name | Delete it and re-paste the expression exactly, using the **fx** box (not by typing into the field directly). |

## How to stop it

Power Automate → **My flows** → click **⋯** next to the flow → **Turn
off** (or **Delete**). Files already saved stay in your OneDrive.

[BUTTON: Next: Prompt Library → Prompt Library page]
