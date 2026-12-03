# Local Agent Studio: Product Specification Document

Version 3.0 · November 26, 2026 · Based on the Product Requirements Document, version 4.0 · Linux desktop app, graphical only

## 1. Purpose and conventions

The Product Requirements Document (PRD) says what Local Agent Studio must do and why. This specification says exactly how it looks, reads and behaves: screens, wording, rules, formats, interfaces and packaging, in enough detail for design, engineering, QA and documentation to work in parallel. Where the two disagree, the PRD wins and this document is corrected.

- Requirement IDs such as BLD-5 refer to the PRD. Section 12 maps each requirement to where it is specified here.
- Everything here is part of version 1.0. There are no phases and no deferred behavior.
- A value marked default is a starting value to confirm on the benchmark. The person can change it under Settings, Advanced, unless it is marked fixed.
- Text in code style is literal on-screen text or a literal value. Screen copy is final wording and follows section 3.
- The app is a GTK 4 and libadwaita application for Linux, built to the GNOME Human Interface Guidelines, installed from native .deb and .rpm packages, and operated only through its window.

## 2. The product in one flow

The person opens the app, which checks the computer and sets up its own AI engine. They describe what they want built, or pick a starter, or open an existing project. The app asks a few quick questions and produces a blueprint: what the software does, its parts, the contracts between them, and the pieces of work, each sized to fit. The person reviews the blueprint and presses Start building. The app builds one piece at a time with a fresh helper for each, runs checks written by a different helper, assembles the pieces in layers, and verifies the whole. The person can run the software, read the code, ask for changes, and restore any earlier state.

| Step | What the person does | What the app does | Screens |
| --- | --- | --- | --- |
| 1 | Opens the app for the first time | Checks the computer, sets up the engine and a model, builds a sample | S1 |
| 2 | Describes what to build, picks a starter, or opens a project | Asks quick questions, reads reference files | S2, S3, S16, S26 |
| 3 | Reviews the blueprint | Shows the summary, parts, contracts, pieces, strategy, size and time | S4, S5, S6 |
| 4 | Presses Start building | Builds, checks, repairs and assembles, piece by piece | S7 |
| 5 | Answers when needed | Raises Needs you only when blocked | S8 |
| 6 | Reads the results | Shows what was checked and what was not | S10 |
| 7 | Runs it, reads the code, goes back | Runs in the sandbox, shows files, diffs and restore points | S11, S12, S13 |
| 8 | Asks for a change | Plans only what must change and builds it | S14 |
| 9 | Saves or shares it | Exports the project and the report | S23 |

## 3. Words and writing rules

### 3.1 Approved labels

| Where | Labels |
| --- | --- |
| Navigation | Home, Projects, Starters, AI models |
| Main buttons | Make a blueprint, Start building, Pause, Stop, Continue, Allow, Change, Skip this piece, Try again, Run, Ask for a change, Go back to this, Rebuild from here, Open the folder, Save results |
| Nouns | request, project, blueprint, part, contract, piece, helper, checks, assembly, strategy, restore point, starter, Needs you |

### 3.2 Words that never appear on default screens

token, context window, prompt, server, API, JSON, endpoint, quantization, GGUF, VRAM, inference, temperature, sandbox, agent, session, repository, commit, branch, lint, merge. They may appear only under Advanced and under Details. An automated scan of every default string enforces this.

### 3.3 Message formula

Every problem message has three parts: what happened, why in one line, and what to do now. Example: `The AI engine stopped. The computer ran out of memory. Choose a smaller AI model or close other apps, then press Try again.` Codes appear only under Details.

### 3.4 Tone and format

- Calm and direct. No exclamation marks, jokes or blame.
- Sentence case for all labels and titles. Buttons are verbs, never `OK` or `Submit`.
- Say what will happen before it happens: `This will change 3 files and add 2 checks.`
- Sizes in GB with one decimal, times as ranges (`about 2 to 3 hours`), and every estimate says so. Numbers and dates follow the person's locale.
- Aim for an eighth-grade reading level. Developers get full detail under Details, never in the main text.

## 4. Window, layout and navigation

- The window uses libadwaita: a header bar with a sidebar button, the screen title and a main menu (Settings, Keyboard shortcuts, Help, About), a sidebar, and a content area. Default size 1200 by 760; it works down to 360 by 500 and the sidebar collapses on narrow windows.
- The sidebar lists Home, Projects, Starters and AI models. While a project builds, the top of the sidebar shows a status row with its name, `Piece 4 of 11` and a Show button, on every screen.
- Dialogs use libadwaita dialogs. Confirmations that can be undone appear as a toast with an Undo button.
- Screens inside a flow (Blueprint, Build, Results) have a Back button in the header.
- The first launch shows S1 over the whole window. After that the app opens on Home, or on the welcome-back dialog (S22) when a project was interrupted.

| ID | Screen | Purpose | Reached from |
| --- | --- | --- | --- |
| S1 | First-run guide | Check the computer, set up the engine and model, build a sample | First launch, AI models |
| S2 | Home | Describe what to build, see starters and recent projects | Sidebar |
| S3 | Quick questions | Settle open points before planning | Make a blueprint |
| S4 | Blueprint | Review summary, map, parts, contracts, pieces, strategy | After planning, Projects |
| S5 | Part and piece panel | Read and edit one part or piece | S4 |
| S6 | Contract | Read and edit one contract in plain words and as code | S5 |
| S7 | Build | Watch progress, checks, activity and restore points | Start building, Projects |
| S8 | Needs you | Decide when the build is blocked or a review is due | S7 |
| S9 | Problem | Recover from a system problem | S7 |
| S10 | Results | Run, read what was checked, what was not, how to run it | End of a build, Projects |
| S11 | Code | Files, viewer and editor, diffs, explanations | S10, Projects |
| S12 | Run | Start and stop the software, see its output | S10, S11 |
| S13 | History | Restore points, changes, going back | S10, S11 |
| S14 | Ask for a change | Add, fix or improve in an existing project | S10, Projects |
| S15 | Projects | List, search, open, archive, delete | Sidebar |
| S16 | Starters | Ready-made beginnings | Sidebar, Home |
| S17 | AI models | Installed models, catalog, engine status | Sidebar |
| S18 | Connect another app | Use LM Studio, Unsloth Studio, Ollama and others | S1, S17 |
| S19 | Settings | Preferences | Main menu |
| S20 | Privacy activity | Every connection the app made | S19 |
| S21 | Help | Plain-language help | Main menu, every screen |
| S22 | Welcome back | Resume an interrupted build | Launch |
| S23 | Save and share | Export project and report | S10 |
| S24 | Report a problem | Create a redacted file | S19 |
| S25 | About | Version, licences, notices | Main menu |
| S26 | Open a project folder | Adopt an existing project | S2, S15 |

## 5. Screen specifications

Each screen lists its layout, content, behavior and states. All screens obey section 10.

### S1 First-run guide (ENG-1 to ENG-10)

A full-window guide with a centered column up to 560 px wide, a `Step 2 of 6` indicator, and Back and Continue buttons. It can be left and resumed; reopening shows `Continue setup`.

1. **Welcome.** Title `Welcome`. Text: `Local Agent Studio plans and builds software for you, on this computer. Nothing is sent anywhere unless you allow it.` Button `Get started`.
2. **Checking your computer.** A spinner with `Looking at your computer...` for up to 30 seconds, then a card with `Memory`, `Graphics`, `Free space`, `Tools found` (for example `Python, Node.js`) and `Protection`, in plain words. Protection reads `Full protection`, `Partial protection` or `Basic protection`, each with one line saying what it means and how to improve it. A verdict: `Your computer works well with this app.`, `Your computer can build small projects, but slowly.`, or `Your computer is below what we recommend. We can still try a small setup.` A link says `I already use another AI app`.
3. **Choose how to power it.** Three cards: `Set it up for me (recommended)` with `Downloads about 5 GB once. Works offline afterwards.`; `Use an AI app I already have`, listing detected apps; and `I have a model file`, which opens the file chooser.
4. **Getting the AI model.** Three choices, `Faster`, `Balanced` and `Best quality`, each with what it is good at, a size and a fit label. Balanced is selected when it works well. `Download and continue` shows a progress bar and text such as `2.1 of 5.0 GB, about 12 minutes left`, with Pause and Resume and the line `You can keep using your computer.` If the download stops: `The download stopped. It will continue where it left off.` With no network: `No internet connection. You can use a model file instead.`
5. **Try it.** `Let's build something tiny` builds a three-piece sample (a page that shows today's date) through the real pipeline with live progress. On success: `It works. 3 of 3 checks passed.` On failure the problem message with `Try a smaller model` and `Show details`.
6. **Ready.** `You're ready.` `It can: build websites, apps, games, scripts and tools; change and fix projects; and explain code.` `It can't: build Android or iPhone apps, or use the internet while it tests.` Button `Start my first project`.

### S2 Home (REQ-1)

A centered column up to 760 px. Heading `What would you like to build?`. A row of choices: `Build something new` (selected), `Change a project`, `Fix a problem`, `Improve a project`, `Understand code`. The last four add a `Choose a project` drop-down and `Open a project folder...`. A large text box with the placeholder `For example: An app to track orders for my bakery, with a customer list and a weekly summary.` Under it, `Add reference files...` (showing a count), `Save in: Projects` (editable) and the primary `Make a blueprint`, enabled when the text has at least 15 characters. Ctrl+Enter does the same; for `Understand code` the button reads `Explain it`.

Below: `Starters`, a grid of six cards with a title and one line, and `See all starters`; then `Recent projects`, the last three with a status (`Built`, `Building`, `Needs you`, `Paused`). The draft text is kept if the app closes. A line at the bottom reads `AI engine ready` with a Change link, or `Starting the AI engine... about 10 seconds`.

### S3 Quick questions (REQ-2)

A dialog titled `A few quick questions`, shown only when the answer would change the software. One to three questions, each with the question text, suggested answers as choices, and `Other...`. Examples: `Should it work without internet?` with `Yes`, `No`, `Doesn't matter`; `Who will use it?` with `Just me`, `My team`, `Customers`. Buttons `Skip, decide for me` and `Continue`. Skipped questions become assumptions on the blueprint. Questions never mention technical settings.

### S4 Blueprint (BPR-1 to BPR-14, REQ-4 to REQ-7)

**Header.** Back, the project name (editable), a chip `Draft`, and a menu (Save as starter, Version history, Start over). Tabs: `Overview`, `Map`, `Parts`, `Pieces`, `Checks`.

**Overview.** Cards in this order:

- `What it will do`: the product summary and a feature list, and `What it won't do`.
- `How I'll know it works`: the acceptance criteria as an editable checklist.
- `How it's made`: the technology in plain words (`A website with a small Python server and a simple database`) with `Change`, which lists the tested alternatives.
- `How I'll build it`: the strategy in plain words (`I'll build the data part first, then the logic, then the screens, and check each part works with the one before it.`) with `Change` offering Layers, Vertical slices and Hybrid.
- `Size and time`: `Medium · 11 pieces · about 2 to 3 hours (estimate)` and a confidence note: `Small apps usually work well. Large projects may need your help along the way.`
- `What this project may do`: three plain lines and the protection level (`Change files in its own folder`, `Use the internet only to add libraries, after asking you`, `Never use the internet while testing`).

**Map.** The visual builder. Parts are large rounded containers with a title and a purpose line, holding piece cards of 200 by 84 px that show the number, a short title, a status icon with its word, and a size dot. Milestones appear as bands. Arrows show dependencies, and hovering an arrow shows the contract it carries. Dragging a piece reorders it within what the strategy allows; a drop that cannot work is refused with `Piece 7 needs piece 4, so it can't come before it.` Dragging from a piece's edge to another adds a dependency, refused if it would make a loop. Double-click opens S5. Controls: zoom in, zoom out, `Fit to window`, an overview, `Add a part` and `Add a piece`. Keyboard: arrows move focus, `Enter` opens, `Alt+Up` and `Alt+Down` reorder, `L` opens a `Link to...` picker. Every action also exists in the Parts and Pieces tabs.

**Parts.** One card per part: name, purpose, number of contracts, what it depends on, its pieces, and `Edit`.

**Pieces.** A table with order, title, part, files, size dot, uses, and status, with Move up and Move down, and `Add a piece`.

**Checks.** The acceptance criteria and the planned checks in plain words. After building starts, a note reads `The builders can't see or change these.`

**Bottom bar.** `Start building` (primary), a plan check line (`No problems found` or `2 problems`, expanding into a list), and `Working style`, a drop-down with a one-line explanation of Fully automatic, Check each milestone and Check every piece. Errors disable Start; warnings ask for confirmation.

**Making the blueprint.** A full-page status `Making your blueprint...` with three lines that gain a tick as they finish: `Understanding the request`, `Choosing the parts`, `Planning the pieces`, plus elapsed time and Cancel. If it is incomplete: `I couldn't finish the blueprint. Here is what I have so far.`, the partial blueprint and the problems.

**Changing something.** Any edit opens a dialog `This change affects pieces 4, 5 and 9` with a before-and-after list and `Apply changes` and `Keep my version`.

### S5 Part and piece panel (BPR-10)

A side panel, or a dialog on narrow windows.

- **For a part:** `Name`, `What this part does`, `What it offers` (its contracts, each with Edit), `What it needs` (a checklist of other parts), and `Pieces` (a list).
- **For a piece:** `Title`, `What this piece does`, `Files` (names; planned files can be added or removed), `Offers` (contracts it implements), `Uses` (contracts it uses), `Checks that cover it`, `Time limit` (10 minutes, 45 minutes (default), 1 hour, 2 hours), and a size meter that reads `Fits comfortably` under 60 percent of a helper's working space, `Almost full` from 60 to 85 percent, and `Too big. I'll split it into 2 smaller pieces when building.` above 85 percent. Buttons: `Preview what the helper will see` and `Delete piece`.

**Preview.** A dialog with sections `The task`, `What it must offer`, `What it can use` (signatures only), `Files it will change`, `Checks it must pass` and `Project conventions`, and the size meter in pages (about 500 words each). A switch `Show the exact text` (Advanced) shows the real messages.

### S6 Contract (BPR-3)

A panel with `Name` (for example `Save an order`), `In plain words` (editable), `Inputs`, `Outputs`, `What can go wrong`, `Example`, `Offered by` and `Used by`, and `As code`, a read-only stub in a code viewer (editable under Advanced). Editing the plain words makes the planner rewrite the stub and opens the change dialog from S4.

### S7 Build (BLD-1 to BLD-23)

**Header.** Back, the project name, a chip (`Building`, `Paused`, `Needs you`, `Built`), `Pause` (a menu: `Pause after this piece`, `Pause now`) and `Stop`.

**Left rail.** Milestones, then parts, then pieces, each with an icon and a word (`Waiting`, `Checks written`, `Building`, `Checking`, `Repairing`, `Accepted`, `Split`, `Needs you`, `Out of date`) and its time. A split piece shows `Split into 2`.

**Main area.**

- `Piece 4 of 11: Saving orders to the database`, a progress bar over the pieces, and `Time so far 48 minutes. About 1 hour 20 minutes left (estimate).`
- `What the helper is doing`: one plain line, refreshed at most every 5 seconds, such as `Writing the code`, `Running the checks`, `Fixing 2 failing checks (try 2 of 4)` or `Joining the data part to the logic part`. A collapsed `Show details` holds the live text.
- `Checks`: `31 of 36 checks passing so far`, and the recently failing ones in plain words with `Show`.
- `Restore points`: the latest five, such as `Saved: Saving orders to the database`.
- `Run what's built so far`, enabled at the end of each layer and milestone.
- A banner `Needs you` when a question is waiting.

**Pausing.** `Pause after this piece` shows `Pausing after piece 4...`. `Pause now` ends the current attempt, which restarts on continue. A pause reads `Paused after piece 4. Continue when you're ready.` A stop reads `Stopped. You can continue, or rebuild from any restore point.`

**Sleep, battery and disk.** On suspend: `Paused because the computer went to sleep. Continuing...` on wake. Before a long build on battery: `This project may take about 3 hours and your computer is on battery.` with `Start anyway` and `Wait until it's plugged in`. When free space runs low the build pauses with `Your disk is almost full. Free some space, then press Continue.`

**While you were away.** After more than 5 minutes with the window unfocused, a card lists what was built, what needs attention and any check that failed, with `Dismiss`.

**Notifications.** Through the desktop's notification service, only when the window is not focused, for `Needs you: {short question}` and `Your project is built`, each with a Show action.

### S8 Needs you (BLD-7, BLD-13, SAF-4, SAF-9)

A dialog over the Build screen with six forms. Every answer is saved with the time and what was shown.

| Form | Title | Content | Buttons |
| --- | --- | --- | --- |
| Question | `A quick question` | The question with suggested answers and `Other...` | `Answer`, `Decide for me` |
| Library | `Add a library?` | `The app wants to add {name}, {what it does}. It was published {age} ago and {how widely used}.` Details lists registry facts | `Allow`, `Use something else`, `Skip` |
| Stuck | `Piece 5 isn't working yet` | `It failed its checks after several tries and a simpler approach didn't help.` | `Try a simpler version`, `Let me look at it`, `Skip this piece`, `Stop building` |
| Plan change | `The plan needs a change` | A before-and-after of the contract and the pieces it affects | `Apply`, `Keep the plan` |
| Limited protection | `Limited protection` | `Your system can't fully protect your files while testing software. Continue only if you trust this request.` | `Continue`, `Cancel` |
| Review | `Milestone 1 is built` | What works, how many checks pass, `Run it` | `Continue`, `Ask for a change`, `Stop` |

### S9 Problem (ENG-11)

A dialog for system problems such as the engine stopping, the disk filling, a tool missing or the AI model going missing. It follows the message formula in 3.3 and offers `Try again`, `Choose another AI model`, `Open settings` and `Stop building`, with a `Details` expander showing the code. Messages are in section 9.

### S10 Results (RES-1 to RES-5)

**Header.** Back, the project name, a chip (`Built`, `Built, with things to check` or `Not finished`), and the buttons `Run`, `Open code`, `Ask for a change` and `Open the folder`.

**Body, top to bottom.**

1. A headline card: `Your project is ready.` or `Your project is built, but some things need attention.` or `I couldn't finish this project.`, with the big `Run` button.
2. `What was checked`: one row per acceptance criterion with `Passed`, `Failed` or `Not checked` and a reason. A summary line reads `9 passed · 1 failed · 2 not checked`. Failed rows come first and there is no all-green banner.
3. `What was not checked`: for example `How it looks on a phone` or `Speed with a lot of data`.
4. `Known problems`: a list or `None found.`
5. `What I assumed`: each assumption with `Change and rebuild`.
6. `How to run it`: plain instructions with `Copy`.
7. `What's inside`: the parts and files, and the libraries used with their licences.
8. `How it was built`: pieces built, split and retried, the models used and the time taken, with each piece linked to its restore point.

A small line under the headline reads `AI can make mistakes. Check anything important before you rely on it.`

### S11 Code (CODE-1, CODE-2, CODE-7)

A file tree on the left with a badge on changed files, a viewer in the centre with syntax highlighting, line numbers and search, and a collapsible panel on the right. The viewer is read-only until the person turns on `Edit`. Toolbar: `Open in my editor`, `Open the folder`, `Run`. Selecting text shows `Explain this`, which opens a plain-language explanation. The right panel shows `About this file` (its part, piece, contracts and the checks that cover it) and `Changes` (a diff of the last restore point). After a manual change: `You changed this file. The app will keep your version.`

### S12 Run (CODE-4, SAF-8)

A panel with `Run` and `Stop`. Websites show `Opened in your browser at {address}` with `Open again`. Command-line tools show an output area with an input line. Desktop apps show `The app is running in its own window.` A switch `Allow internet for this run` is off, with the line `The software will be able to reach the internet.` Running with full access needs the confirmation `This lets the software act as you on this computer. Only continue if you trust it.` A `Run history` list keeps earlier outputs.

### S13 History (CODE-3, BLD-19)

A timeline of restore points, newest first. Each shows a plain message, the time, the piece and the checks status, and manual changes appear as `You changed 2 files`. Actions: `View changes`, `Go back to this` and `Rebuild from here`. Going back asks `Go back to this point? Later work is kept in history and you can return to it.` A filter shows only milestones.

### S14 Ask for a change (CHG-1 to CHG-3, CHG-6)

A page with the heading `What would you like to change?` and three choices: `Add something`, `Fix a problem` and `Improve it`. A text box takes the request. For `Fix a problem` there is an extra box, `Paste any error message`. For `Improve it` a list offers `Add checks`, `Write documentation`, `Clean up the code` and `Make it faster`, each with a measurable goal (`Reach 80% of the code covered by checks`, `Make this action at least 2 times faster`). `Make a change plan` shows a card: `This will change 3 pieces and add 2 checks. About 25 to 40 minutes (estimate).` with the pieces before and after, the new pieces, and the checks affected. `Build the change` starts the build on the Build screen, and the Results screen updates when it ends.

In an existing project the card adds `Your changes are made on a separate copy. You choose what to bring into your project.` At the end a `Review and bring in` dialog lists changed files and parts of files with checkboxes and a diff, with `Bring in selected`, `Bring in everything` and `Leave it`.

### S15 Projects (RES-6)

A search box and filters `All`, `Needs attention` and `Built`. At the top, `Up next` lists waiting projects that can be reordered and removed. Below, each project as a row with name, status, date, `4 of 11 pieces` and size. A row menu has `Open`, `Rename`, `Use this request again`, `Archive`, `Open the folder` and `Delete`; Delete asks `Delete this project and its files? This can't be undone.` A footer shows `Projects use 3.2 GB` and `Clean up...`, and a button `Open a project folder...` starts S26. Empty state: `No projects yet. Describe what you'd like to build on Home.`

### S16 Starters (BPR-13)

Two sections, `Ready-made` and `My starters`. Each starter is a card with a title and one line, and `Use this starter`, which opens a short form of plain questions and then `Make a blueprint`. Every form ends with `Anything it must never do?`, whose answer goes into `What it won't do`.

| Starter | The form asks | Typical parts |
| --- | --- | --- |
| Personal website | Your name, what to show, the style | Pages, styles, contact form |
| To-do or habit tracker | What to track, daily or weekly | Data, logic, screens |
| Budget tracker | Categories, currency, monthly view | Data, calculations, screens, import from a spreadsheet file |
| Notes app | Folders or tags, search | Storage, search, editor screen |
| Small game | Which game, how hard | Game loop, rules, drawing, scores |
| Calculator or converter | Which calculations or units | Logic, screen |
| File-organising script | Which folder, which rules | Scanner, rules, mover with a practice mode |
| Data dashboard from a spreadsheet file | Which file, which charts | Reader, calculations, charts, page |
| Inventory manager | Items, low-stock alerts | Data, logic, screens, report |
| Invoice maker | Business details, items, tax | Data, calculations, printable output |

`My starters` offers `Rename`, `Edit description`, `Duplicate`, `Delete`, `Export to file` and `Import from file`. A blueprint can be saved as a starter from the S4 menu.

### S17 AI models (ENG-5, ENG-8, ENG-12, ENG-14)

- **Engine card.** `AI engine: Built-in. Ready.` or `Using LM Studio.` with the model in use and a speed word (`Fast`, `Medium`, `Slow`).
- **On this computer.** Each installed model with its size, a fit label, an `In use` chip and a menu (`Use this model`, `Remove`). A line shows free space. `Add a model` opens the catalog and `Import a model file...` opens the file chooser. `Models folder` shows the location with `Change`.
- **Catalog.** Cards grouped as Faster, Balanced and Best quality, each with what it is good at, which programming languages it handles well, download size, memory needed, the licence in plain words (`Free to use, including for work`) and its source.
- **Other apps.** Connected apps with a status and `Connect another app`.
- Removing: `Remove this model? This frees 5.0 GB. You can download it again later.`

### S18 Connect another app (ENG-10)

A three-step dialog.

1. `Which app?` A list of LM Studio, Unsloth Studio, Ollama, llama.cpp server, vLLM and `Another app`, each with `Running` or `Not running` detected on this computer. For one that is not running: `Open the app and start its local server, then press Check again.`
2. `Access key` (only when needed). `LM Studio: create an access key in its server settings.` `Unsloth Studio: create a key under Settings, then API.` Storage message: `Your key is kept in your system's password manager.` or `Your system has no password manager set up, so the key will be forgotten when you close the app.` The address appears under `Advanced details`.
3. `Choose a model`. The app's models are listed, a sample runs, and `Use this app` saves it. For Unsloth Studio: `Unsloth Studio can run its own tools. This app switches them off for every request.` If the server accepts tools anyway: `This app has tools turned on. Turn them off in Unsloth Studio for extra safety.`

### S19 Settings (SYS-1, SYS-2)

A libadwaita preferences window with these pages.

| Page | Contents |
| --- | --- |
| AI engine and models | Engine (Built-in or another app), default model, `Free memory after [10 minutes] of no use`, `Use the graphics card` (Auto, Always, Never) |
| Folders | Default projects folder, models folder, library cache location and size limit with `Clean up` |
| Building | Working style (default Fully automatic), time limit per piece (45 minutes), time limit per project (24 hours), `Warn me before long builds on battery power` |
| Safety | The protection level with an explanation and `Check again`; the allowed commands for each kind of project (read-only); the approved libraries (searchable); `Ask me about every new library` (on); the library cache |
| Privacy | `Privacy activity` (opens S20), `This app never sends usage data.`, `Back up app settings and starters`, `Restore from a backup`, `Delete all my data` (a dialog that names what will be deleted) |
| Appearance | `Text size, contrast and animation follow your system settings.`, a switch `Reduce animation` |
| Language | `The interface follows your system language. English is available.` |
| Advanced | A switch `Show advanced settings`. When on: exact helper instructions, models by stage, working-space details and cap, engine options (graphics layers, threads), extra allowed commands, connection addresses, `Look for new models` (off), log detail, and `Report a problem...` |

### S20 Privacy activity (SYS-7)

A list of connections, newest first, each with the time, the destination, the reason and the size: `Downloading the AI model`, `Checking the library chartly on the package registry`, `Downloading the library flask for Bakery orders`, `Talking to LM Studio on this computer`. A header reads `Everything else stays on this computer.` Filters by day, and `Clear this list`.

### S21 Help (SYS-3)

A two-pane window with a topic list and a search box. Topics: `What can this app build, and what can't it?`, `Getting started`, `Writing a good request`, `Understanding the blueprint`, `How the app builds in pieces`, `Needs you and what to answer`, `Reading the results`, `Running and changing your software`, `Working with an existing project`, `Staying safe: protection levels and libraries`, `AI models and your computer`, `Using another app`, `Privacy`, `Keyboard and screen reader tips`, `Words used in this app`, `If something goes wrong`. Every screen has a `?` button that opens the matching topic, and every message's code is explained here.

### S22 Welcome back (BLD-18)

A dialog at launch: `Your project was interrupted at piece 7 of 11.` `Bakery orders stopped unexpectedly. Pieces 1 to 6 are saved.` Buttons `Continue`, `Look at it first` and `Not now`. With several interrupted projects it lists them.

### S23 Save and share (RES-5, CODE-6)

A dialog. `What to save`: `The project as an archive` and `The report`. Report format: Markdown, HTML or PDF. A switch `Keep the AI-assistance note in the README` (on). The destination uses the file chooser, and a switch `Open when saved`. The estimated size is shown.

### S24 Report a problem (SYS-9)

A dialog: `This creates a file on your computer with details that help fix the problem. Nothing is sent anywhere.` `Included:` app version, a summary of your computer, the protection level, recent error codes and the engine log with names and code removed. `Not included:` your requests, files and projects. A switch `Also include the text of the helpers' work`, off, with `This may contain your code.` Button `Save the file...`.

### S25 About (SYS-10)

The name, the version, and `Parts of this software were written with AI assistance.` Then `Licences` listing bundled software, including llama.cpp under the MIT licence with its text, uv, the code parsers and each installed model's licence. Support and security contact details.

### S26 Open a project folder (CHG-4, CHG-5)

A flow in a dialog. `Choose a folder` opens the file chooser. The app refuses a home folder, a system folder or another project: `This folder can't be used. Choose the folder that holds one project.` Then `Looking at your project...` and a findings card: `Language: Python`, `Files: 48`, `Checks found: 34`, `How to run: ...`, and `Version history: found` or `Version history: none. Create it?` with `Create` and `Skip`. Then `Running your existing checks...` and `31 pass, 3 fail`, which becomes the baseline. Buttons `Use this project` and `Cancel`. If a tool is missing: `This project needs Node.js, which isn't installed.` with `Install it for me` (through the system's installer, with the person's approval) and `Continue without checking`, which marks all results Not checked.

## 6. Behavior specifications

### 6.1 Computer check (ENG-2, ENG-4, ENG-15)

The check runs in this order and produces one computer summary.

1. **Memory.** Total and available system memory from the kernel's memory report.
2. **Graphics.** The Vulkan devices from the engine's own device listing, each with name, integrated or discrete, and reported memory. Where readable, also the driver's memory counters; for integrated AMD graphics the shared pool (GTT) as well as the small reserved block, using the larger plausible figure.
3. **Disk.** Free space in the projects folder, the models folder and the library cache.
4. **Processor.** Architecture, thread count and the vector features the engine reports.
5. **Tools.** For each of Python, Node.js, npm, Go, Rust and its package tool, C and C++ compilers, and git, run its version command with a 3-second limit and record what is found.
6. **Safety features.** Try to create a Landlock ruleset and record the highest version the kernel accepts; confirm that seccomp filters can be installed; try to create user and network spaces in a child process; and read the system setting that restricts them on Ubuntu. From these, set the protection level: **Full** when file limits, system-call limits and separate user and network spaces all work; **Partial** when file and system-call limits work but separate spaces do not; **Basic** otherwise.
7. **Test load.** Load the smallest model that suits the machine and generate about 20 words. Record load time, memory, and reading and writing speed in words per second. If the load fails, retry with fewer layers on the graphics card, then the processor only, and keep the first working setting.
8. **Summary.** All of the above, plus a tier.

Usable memory is 90 percent of the graphics memory when the working setting uses the graphics card, and otherwise available system memory minus 3 GB. The tier is **Lite** under 6 GB usable, **Standard** from 6 to 14 GB and **Plus** above 14 GB. The working-space cap is 16K for Lite, 24K for Standard and 32K for Plus, lowered if the memory for the window (the cache) would not fit in usable memory minus the model and 1 GB. The cache is 16-bit by default, 8-bit when memory is tight, and never 4-bit. These thresholds are defaults to confirm on the benchmark. One word is about 1.3 model tokens; the interface only ever shows words and pages.

### 6.2 Model fit and recommendation (ENG-5, ENG-8)

For each catalog model, the memory it needs is its file size plus the cache for the working space plus 1 GB. Its predicted speed is the measured speed from the test load multiplied by the test model's size divided by this model's size.

| Fit label | Rule |
| --- | --- |
| Works well | Needs at most 80 percent of usable memory and a predicted writing speed of at least 8 words per second |
| Works but slowly | Fits in usable memory and the predicted speed is at least 2 words per second |
| Too big for this computer | Anything else |

Balanced is the largest model that passed the product's build tests and works well, or that works but slowly (with a warning) if none does. Faster is the smallest that passed. Best quality is the largest that is not too big. The first-run guide selects Balanced.

### 6.3 Download manager (ENG-6, ENG-7)

- Before starting, require free space of the file size plus 10 percent, else show `You need about 7 GB of free space. Free some space and try again.`
- Download over HTTPS from catalog sources only, with certificate checks, into a `.part` file in the models folder, using range requests so any interruption can resume. One connection at a time.
- Retry after 2, 5, 15 and 60 seconds and then every 60 seconds, up to 10 times per interruption, then pause with `The download stopped. Check your internet connection, then press Resume.`
- Progress updates every second. Speed is averaged over 10 seconds and time left is shown as a range.
- On completion compute SHA-256 and compare it with the catalog. On a mismatch delete the file and offer `Download again`.
- The system's proxy settings are used. Only one download runs at a time.
- An imported file must start with the expected model-file marker. If its SHA-256 is not in the catalog the app shows `This file isn't in the app's list, so it hasn't been tested. It may work poorly.` with `Use it anyway` and `Cancel`.

### 6.4 The built-in engine (ENG-3, ENG-4, ENG-11)

- **Start** on first need as a separate process: the bundled llama.cpp server on 127.0.0.1 and a random free port, a random 32-byte key in a file only the person can read, the chosen model, the working-space cap as its window, graphics layers and threads from the working setting, a single slot (one helper at a time), and its web page switched off. Exact option names are confirmed against the pinned llama.cpp version during the build.
- **Health.** While a build runs, check every 5 seconds. With no answer for 20 seconds, or if the process exits, restart once, abort the current attempt and run the same piece again. A second failure within 10 minutes shows S9 with `The AI engine stopped.`
- **Idle.** After the idle time (default 10 minutes with nothing building) stop the process to free memory. It starts again on next need in about 10 seconds.
- **Models by stage.** When two models fit one after another, the planner stage loads the stronger model, and the engine is restarted with the coding model before the first piece. The swap happens between stages, never inside a piece.
- **Quit.** Ask the process to stop, and end it after 5 seconds if it has not.

### 6.5 The working-space budget (BLD-3, ENG-15)

For every helper session the app computes, with code and before the helper starts:

- **W**, the working space: the smaller of the model's maximum and the cap from 6.1.
- **R**, the reserved reply: the smaller of 4,096 tokens and 25 percent of W.
- **P**, the fixed instruction text: at most 700 tokens, the same for every session of a role.
- A margin of 5 percent of W.
- **A**, the space available for the packet: W minus R minus P minus the margin.

The packet is assembled in this order, and trimmed from the bottom when it exceeds A.

| # | Section | Share of A | If too big |
| --- | --- | --- | --- |
| 1 | The task: purpose, files, size limits | Always in full | Split the piece |
| 2 | The contracts the piece implements | Always in full | Split the piece |
| 3 | The files to change | In full up to 40 percent | Only the functions to change in full, and signatures of the rest; if still too big, split |
| 4 | The checks for this piece | Up to 20 percent | Failing checks in full, names of the rest |
| 5 | What it can use: signatures and contracts from the code map and the ledger | Up to 25 percent | Keep the highest-ranked, drop the rest |
| 6 | Project conventions | Up to 5 percent | The short version |
| 7 | Failure output (repairs only) | Up to 15 percent | The first and last 30 lines, and the frames in the project's own files |
| 8 | A note on earlier attempts | Up to 5 percent | Names of failing checks and change sizes |

If sections 1 and 2 plus the minimum of section 3 do not fit in A, the piece is split (6.12). Inside a session, results of commands older than the last two turns are replaced with a one-line note, which is observation masking, and a session lasts at most 12 turns; a new session starts for every repair. No model is ever asked to summarise a history. Token counts come from the engine's counting call when it has one, and otherwise from characters divided by 3.5 with a 15 percent margin. The interface shows pages (about 500 words, or about 700 tokens, each).

### 6.6 The code map (BLD-4)

1. Parse every source file with the parser for its language and extract definitions and references.
2. Build a graph with a node for each file and an edge for each reference between files.
3. Rank files and symbols with personalised PageRank (damping 0.85), seeded on the piece's own files and those of the pieces it depends on.
4. Render symbols file by file in rank order, each as its signature and the first line of its description, until the budget for section 5 of the packet is filled.
5. Update incrementally: when a file's hash changes, re-parse only that file. For a language without a parser, fall back to an outline from common patterns.

The code map also answers the helper's `find_symbol` requests.

### 6.7 The blueprint in layers (BPR-1 to BPR-9)

Each layer is a fresh session that sees only the layer above and the contracts it depends on.

| Layer | Input | Output |
| --- | --- | --- |
| 1 System | The request, the answers, up to 2,000 tokens of relevant reference excerpts, and the list of tested stacks | The product summary (goal, users, features, what it won't do), up to 30 acceptance criteria, the technology choice, a size class |
| 2a Parts | The layer 1 output | The parts (name, purpose, dependencies), at most 12 by default |
| 2b Contracts, one session per part in dependency order | The layer 1 summary, the part's purpose, and the contracts of the parts it depends on as code stubs | The part's contracts as typed stubs with descriptions and examples, and plain-language text |
| 3 Pieces, one session per part | The part's purpose and contracts, and the file rules (at most 300 lines per file) | The pieces: files, functions, contracts implemented and used, an outline of the checks |
| 4 Order and milestones (code) | The pieces and dependencies | The build order for the chosen strategy and the milestones (a runnable version at most every 15 pieces) |

Size classes are Small (up to 15 pieces), Medium (16 to 40) and Large (more than 40, which always uses milestones). Defaults: at most 12 parts, 12 pieces per part and 80 pieces in all (hard limit 200).

Strategy: the planner proposes Layers when each part depends only on lower parts and the features share the same foundations, Vertical slices when the features are independent of each other, and Hybrid by default for Medium and Large. Code then checks that the order respects every dependency.

| Check | Condition | Message |
| --- | --- | --- |
| BP-01 | A layer's output is not in the expected format | `The blueprint couldn't be read.` |
| BP-02 | A contract a piece uses does not exist | `Piece 5 uses a contract that isn't defined.` |
| BP-03 | The dependencies contain a loop | `Parts 2, 4 and 2 depend on each other in a loop.` |
| BP-04 | A piece would exceed the budget even after splitting | `Piece 7 is too big to build with this AI model.` |
| BP-05 | An acceptance criterion has no check planned | `The criterion 'Orders can be exported' has no check.` |
| BP-06 | A file belongs to no part, or exceeds 300 lines | `The file orders.py has no part.` |
| BP-07 | Names are inconsistent across contracts | `The contract 'Save an order' is called 'Store order' elsewhere.` |
| BP-08 | More parts, pieces or files than the limits | `This project has 95 pieces. The limit is 80.` |
| BP-09 | The build order breaks a dependency | `Piece 6 comes before piece 4, which it needs.` |
| BP-10 | The technology is not one of the tested stacks | `This technology isn't supported yet.` |

Failures are sent back to the layer that made them with the list of problems, up to three times. After that the app keeps the longest valid beginning, marks the first bad item, and shows the problems in plain words with a Needs you.

### 6.8 Change plans (CHG-1 to CHG-3)

1. Rank the code map and the contract ledger against the request to find the candidate pieces and contracts.
2. A fresh planner session receives the request and only those candidates, as signatures, and returns a change plan: the pieces to change, new pieces, changed or new contracts, and the checks to add or update.
3. The blueprint checks in 6.7 run on the change plan.
4. Code works out the closure: every piece that depends on a changed contract is marked to be rebuilt, and every check that covers a changed piece is marked to run.
5. The person sees the plan as a before-and-after. Only the marked pieces are built.

For `Fix a problem`, the Tester first writes a check that fails because of the problem, and the fix is done when that check and all earlier ones pass. For `Improve it`, the goal is measured with the project's own tools (the share of code covered by checks, or a timed run) and reported at the end.

### 6.9 Opening an existing project (CHG-4)

1. Detect the language from the files and the tools from the project's own manifest files.
2. Work out the commands to build, run and check from those files (for example the scripts in a Node.js manifest, or the check runner a Python project configures).
3. Run the existing checks in the sandbox and record which pass and which fail as the baseline.
4. Read the style: formatter settings, line length and naming from the code.
5. Build the code map and a reverse blueprint: parts from the top-level packages, contracts from the public symbols. It is stored in the project's hidden `.studio` folder.
6. Make a separate branch for the app's work and say so in plain words. Nothing on the person's own branch changes until they bring changes in.

### 6.10 Scaffold (BLD-1)

When the person presses Start building, code, not a model, creates the project:

1. The project folder, with version history started.
2. The stack's template: source layout, check folder, tool configuration, an ignore file, a README skeleton and the lockfile setup. Python projects get a locked environment from uv; Node.js projects get a lockfile.
3. A hidden `.studio` folder holding `blueprint.json`, `ledger.json` and `conventions.md`. The conventions file is short (it must fit 5 percent of a packet) and states naming, structure, formatting commands and error-handling style, taken from the stack template and from any style found in the code.
4. Every contract as a typed stub whose body raises a not-implemented error.
5. A first restore point, `Project created`.

### 6.11 The Tester: checks first (BLD-5)

- **Input.** The piece's contracts (stubs, plain text and examples), the product-summary lines that mention it, and the stack's check framework. No implementation is ever given.
- **Output.** Check files for the piece in the stack's contract-check folder. Rules: call only public contracts; be deterministic; use no network, no sleeping and no unseeded randomness; name every check by what it verifies in plain words. The Tester records the expected number of checks and which pieces and acceptance criteria each covers.
- **Red check.** The runner runs the new checks against the stubs. Every check must fail. A check that passes on a stub is vacuous and goes back for up to two rewrites, after which it is dropped and its criterion is marked Not checked.
- **Held-out checks.** After the piece checks, a separate Tester session writes the acceptance checks, one or more per acceptance criterion, from the product summary and the part contracts, and one integration check set per layer. These are kept in the app's data folder, not in the project, until the layer or final assembly needs them.
- **Protection.** Check files are made read-only, mounted read-only in the sandbox for Builders, and their hashes are recorded. A different model may write checks if one is available.

### 6.12 Splitting a piece (BPR-8, BLD-7)

The Splitter receives the piece, its contracts, the budget and the reason. It returns two to four smaller pieces, with private contracts for any new internal function. Code validates that together they cover the original responsibilities, that each fits the budget, and that no new loop appears. The Tester writes checks for new contracts only. The original piece's checks remain and run as a parent check once its children are accepted. The depth of splitting is limited to three.

### 6.13 The Builder (BLD-6)

The Builder works through these abilities only:

| Ability | What it does |
| --- | --- |
| `read_file` | Reads a project file, by line range for large files |
| `find_symbol` | Asks the code map where a name is defined and how it is used |
| `list_files` | Lists files in a project folder |
| `edit_file` | Changes a file by search-and-replace blocks, or whole-file for models that handle that better. The format is chosen from the capability test and switched after two failed applications |
| `run_checks` | Runs the piece's allowed commands through the trusted runner and returns trimmed results |

There is no shell and no network. Edits are limited to the piece's own files and an allowlist of configuration files (the manifest, and the lockfile only through the dependency gate). Edits to check files, to `.studio`, or outside the project are refused and reported. A session lasts at most 12 turns. The fixed instructions say: follow the contracts exactly; never weaken or edit a check; if a check seems to contradict a contract, report a conflict and stop; use the project's conventions; keep files under 300 lines. The Builder ends with a short note (what changed, any deviation, anything unresolved), which is checked for format. A conflict report becomes an amendment (BPR-12).

### 6.14 The trusted runner and test integrity (BLD-12, SAF-5)

A separate helper program, started by the app, is the only thing that launches commands. For a check run it:

1. verifies the hashes of the check files and the framework's configuration;
2. runs the formatter, then the build or type check, then the checks, each in the sandbox;
3. collects results through a channel that the code under test cannot write to;
4. compares the number of checks that ran with the expected number;
5. trims the output for the next packet.

| Rule | What it enforces |
| --- | --- |
| T-01 | Check files are read-only for Builders and are mounted read-only in the sandbox |
| T-02 | Hashes of check files and framework settings are verified before and after every run |
| T-03 | A run that executes fewer checks than expected counts as failed |
| T-04 | Skipped or expected-to-fail checks count as failures unless the Tester declared them |
| T-05 | Changes to the framework's configuration by a Builder are refused |
| T-06 | Code that returns literal values identical to the expected values in the checks is flagged and sent back for repair |
| T-07 | Held-out checks live outside the project and are copied in read-only only for their assembly run |

### 6.15 The repair ladder (BLD-6, BLD-7)

A piece gets one build and up to three repairs. Each repair is a fresh session with the packet in 6.5, including the trimmed failure. If the same checks fail after two attempts in a row, the remaining repairs are skipped. The ladder then runs in this order, each rung ending as soon as the piece passes:

1. **Split** the piece (6.12), if it has more than one function.
2. **A different approach:** up to two fresh Builders told what failed and that they must propose another way.
3. **A stronger model:** up to two attempts, if another installed model fits.
4. **Needs you,** with the Stuck form in S8.

A piece has at most 10 attempts in all, not counting its children.

### 6.16 Accepting a piece (BLD-8)

A piece is accepted only when all of these hold, checked by code:

- the formatter leaves no changes, the build passes and, where the stack has one, the type check passes;
- the piece's checks pass and their count equals the expected count;
- the checks of the pieces it depends on and of the pieces that depend on it still pass;
- every public name in the code matches its contract exactly (names, parameters, types);
- only allowed files changed, no file exceeds 300 lines, the secret scan is clean, and the dependency gate has no open item.

Then the app makes a restore point with the message `Built: {piece title}`, updates the code map, and writes the piece's public interface into the ledger by reading the code.

### 6.17 Layered assembly (BLD-9)

After each layer or slice, the Assembler receives that layer's contracts from the ledger, the entry-point and configuration files listed as assembly files in the blueprint, and the layer's integration checks. It may edit only the assembly files. The runner then runs the layer's integration checks and all earlier checks. A failing check names the pieces it covers; each of those gets a targeted repair session with the failure, for up to three rounds per layer. If no piece is named, the Assembler repairs. A layer that still fails raises the Stuck form for that layer.

### 6.18 Final assembly and verification (BLD-10, BLD-11)

1. Copy the held-out acceptance checks into the project read-only.
2. Start the software for its kind and run the gates below.
3. Trace each failure to pieces by the checks' coverage and by the files in stack traces, and repair them, for at most three rounds.
4. Store every gate's result, including those that could not run.

| Kind | Gates | Reported as Not checked |
| --- | --- | --- |
| Website | Every page loads; scripts run without errors in a headless browser if one is installed; acceptance checks; links work | How it looks in each browser and on a phone, unless a check exists |
| Command-line tool | Starts and shows its help; the README's examples run with the expected output; acceptance checks | Behavior with unusual input not covered by a check |
| Python and GTK 4 desktop app | Starts and closes cleanly (the app asks to show the window for a few seconds); acceptance checks on its logic | Layout and appearance |
| Game | Starts, runs 300 steps through the test hooks without errors, and the rules checks pass | How it feels to play |
| Library | Imports cleanly; examples run; acceptance checks | Use with other libraries |
| Server or API | Starts, each endpoint answers as its contract says, acceptance checks | Load and long-running behavior |
| Other languages | The project's own build and check commands | Everything, when the project has no check runner |

### 6.19 The sandbox (SAF-2, SAF-3, SAF-5)

| Command class | Files readable | Files writable | Network | Limits |
| --- | --- | --- | --- | --- |
| Format, build, check | The project, the toolchain folders, system libraries | The project (not the check folder for Builders) and a temporary folder | None | 5 minutes, 2 GB, 256 processes, 5 MB of output per stream, files up to 100 MB |
| Run (preview) | The same | The same | None, unless `Allow internet for this run` is on | Same, without the time limit; Stop always works |
| Install a library | The app's library cache, the toolchain | The project's environment folder | None | Same as build |
| Explain or read | The project | Nothing | None | 2 minutes |

To start a command the launcher creates a temporary folder, applies a Landlock ruleset for the paths above, installs a system-call filter that refuses mounting, kernel modules, debugging other processes and similar calls, and, when the system permits, enters separate user, process, file and network spaces with read-only bind mounts. It sets resource limits, runs the command, and ends the whole process group on timeout. The protection level (6.1) says how much of this applied. At Basic the network cannot be blocked, so the app asks for consent once per project (S8, Limited protection) and the results record the level used. On Ubuntu the package's AppArmor profile is what allows the separate spaces.

### 6.20 The dependency gate (SAF-4)

Any library a Builder asks for goes through these steps. The numbers are defaults.

| Step | Check |
| --- | --- |
| D-01 | Normalise the name for its registry. |
| D-02 | On the approved list: allow. |
| D-03 | Otherwise look it up in the official registry. It must exist, and its release history, weekly downloads, maintainers and source link are recorded. |
| D-04 | A name within an edit distance of 2 from a popular library, but not equal to it, is blocked as a likely misspelling and offered as a Needs you with the correct name. |
| D-05 | Younger than 90 days, or under 1,000 downloads a week: ask the person (S8, Library). |
| D-06 | A licence that needs care (strong copyleft or none) is shown in the question. |
| D-07 | Pin the exact version and its hashes in the lockfile. |
| D-08 | The app, not the sandbox, downloads the files, checking each against the registry's hash and allowing only binary packages for Python and no install scripts for Node.js. |
| D-09 | The sandbox installs from the local cache with no network. |

### 6.21 Watchdogs, limits and defaults (BLD-14, BLD-20)

| Setting | Default | Range or note |
| --- | --- | --- |
| Time limit per piece | 45 minutes | 10 minutes to 4 hours |
| Time limit per project | 24 hours | 1 hour to 168 hours |
| Time limit per command | 5 minutes | 1 to 30 minutes |
| Wait for new words from the AI | 180 seconds | 30 to 900 seconds |
| Attempts before escalating | 1 build and 3 repairs | Fixed |
| Attempts in all per piece | 10 | Fixed |
| Turns per helper session | 12 | Fixed |
| Reply length | 4,096 tokens (about 2,900 words), at most 25 percent of the working space | Up to the model's limit |
| Pieces per project | 80 | At most 200 |
| File size | 300 lines | 100 to 1,000 lines |
| Library cache | 5 GB | 1 to 50 GB |
| Free memory when idle | After 10 minutes | 1 to 120 minutes, or never |
| Meter thresholds | Almost full from 60 percent, split above 85 percent | Fixed |

Watchdogs: the same edit or the same failure repeated three times; no change in the failing checks across two attempts; a piece past its time limit; the project past its limit; and free disk below 10 GB or twice the model size. Each triggers the ladder in 6.15 or a pause with an offer to extend.

### 6.22 Pausing, crashes and resume (BLD-18)

Pause after this piece stops the scheduler before the next piece. Pause now aborts the helper, marks the attempt aborted and returns the piece to Waiting. Stop aborts and marks the remaining pieces Stopped. After a restart, the app replays the event log. An attempt that started but did not end is marked aborted. The project folder is returned to its last restore point, and any partial work is kept on a labelled side copy in the project's history. The piece restarts as a new attempt. A command that changed anything outside the project is listed for confirmation before a retry. Waiting projects run one at a time in the order shown in Up next.

### 6.23 Redo from here (BLD-19)

Choosing `Rebuild from here` on a piece or restore point shows a dialog listing the pieces from there onward. On confirming: the project returns to that restore point, those pieces become Out of date and then Waiting, their earlier attempts and restore points stay in history, and the scheduler restarts at that piece. The Results screen then offers `See what changed`.

### 6.24 Time estimates (ENG-9)

For each piece the estimate is the words in its packet divided by the reading speed, plus the expected words it will write (400 for a normal piece) divided by the writing speed, multiplied by 1.6 for expected attempts, plus the median time a check run takes for the stack (20 seconds by default). Add 10 percent for assembly. The range is 0.7 times to 2.0 times the total, rounded to 10 minutes. As pieces finish, the estimate is corrected with the running average. Estimates are labelled `estimate`.

### 6.25 Honest results (RES-1, RES-2)

- A criterion is **Passed** only when every check that covers it ran, the count equals the expected count, and all passed, in a run whose protection level is recorded.
- It is **Failed** when any covering check failed after the final repair round.
- It is **Not checked** when no check could be written (for example how it looks), a tool needed to run it is missing, or a gate could not run. The reason is always shown.
- The chip is `Built` only when every criterion Passed. It is `Built, with things to check` when none Failed but some are Not checked or there are known problems. It is `Not finished` when any Failed or the build stopped.
- `Known problems` lists failing checks, warnings from the gates, and pieces that needed the ladder beyond the first repair.
- `What was not checked` lists the Not checked reasons in plain words, plus the always-present items for the project kind in 6.18.

### 6.26 Edits by the person (BLD-23)

At the start of each piece the app compares the project with its last restore point. Changes it did not make are saved as a restore point `You changed 2 files`. Pieces whose files changed are marked `Changed by you` and are not rebuilt unless asked. If a piece must edit a changed file, the Builder receives the person's version as its baseline. If a check then fails because of the person's change, the app raises a Needs you and explains which file and why. It never overwrites a person's edit.

## 7. Data specifications

### 7.1 Blueprint format (BPR-1 to BPR-14)

The blueprint is one JSON file, `.studio/blueprint.json`, with `format_version` (1), `id`, `name`, `request`, `created`, `stack`, `size_class`, `strategy` (layers, slices or hybrid), `working_style`, `summary` (goal, users, features, non\_goals), `criteria`, `assumptions`, `parts`, `pieces`, `milestones`, `checks` and `assembly_files`.

| Part field | Type | Rule |
| --- | --- | --- |
| id | text | `p1`, `p2`, unique |
| name, purpose | text | Plain words |
| depends\_on | list | Ids of other parts; no loops |
| contracts | list | Ids of the contracts it offers |

| Contract field | Type | Rule |
| --- | --- | --- |
| id | text | `c1`, `c2`, unique |
| part | text | The part that offers it |
| name, plain\_text | text | `Save an order` and its description in plain words |
| signature | object | Language-neutral: name, parameters with types, return type, errors raised |
| examples | list | At least one input and expected output |
| stub | object | File and symbol of the typed stub |
| used\_by | list | Piece ids |
| version | number | Increases on every amendment |

| Piece field | Type | Rule |
| --- | --- | --- |
| id | text | `k1`, `k2`, unique; shown as `Piece 1` and so on |
| part, milestone | text | Where it belongs |
| title, purpose | text | Plain words |
| files | list | Paths; each at most 300 lines |
| implements, uses | list | Contract ids |
| depends\_on | list | Earlier pieces |
| checks | list | Check ids that cover it |
| est\_packet\_tokens | number | Computed by code |
| order | number | Position in the build order |
| time\_limit\_minutes | number | Default 45 |
| status | choice | waiting, checks\_written, building, checking, repairing, accepted, split, needs\_you, out\_of\_date, changed\_by\_you |

| Check field | Type | Rule |
| --- | --- | --- |
| id | text | `x1`, `x2`, unique |
| kind | choice | piece, layer or acceptance |
| covers | list | Piece ids and criterion ids |
| file | text | Path to the check file |
| expected\_count | number | How many checks the file holds |
| sha256 | text | Fingerprint of the file |
| held\_out | yes or no | True for layer and acceptance checks until their run |

A criterion has `id` (`a1`, `a2`), `text` and a status of passed, failed or not\_checked with a reason. An assumption has `id`, `text`, `origin` (planner or question) and `affects`.

### 7.2 The contract ledger (BLD-8)

`.studio/ledger.json` records, for every accepted contract, the symbol path, the signature extracted from the code by the parser, the file, the piece, a hash of the signature, and the restore point where it was accepted. Packets use the ledger, not the Builder's own description.

### 7.3 The piece note

A Builder ends with a note: `piece`, `changed_files`, `deviations`, `unresolved`, and optionally `conflict` (the check involved and why it seems to contradict a contract). The app checks that `changed_files` is a subset of the allowed files.

### 7.4 Events (BLD-18)

Every event has `event_id`, `project_id`, `seq`, `time` (UTC), `format_version`, `previous_hash` and `hash`. The details are:

| Event | Details |
| --- | --- |
| project.created | stack, strategy, limits |
| blueprint.approved | blueprint fingerprint |
| piece.ready, piece.out\_of\_date | piece |
| helper.started | piece, role, engine, model, settings, working-space size |
| space.built | piece, section sizes, trimmed sections |
| command.run | piece, command class, protection level, duration, result reference |
| checks.result | piece, expected count, run count, passed, failed |
| attempt.ended | piece, attempt, outcome |
| piece.split | piece, new pieces |
| piece.accepted | piece, restore point, ledger entries |
| library.checked, library.added, library.blocked | name, registry facts, decision |
| needs\_you.raised, needs\_you.answered | form, what was shown (fingerprint), answer |
| amendment.applied | contract, before and after fingerprints |
| assembly.result | layer, checks, outcome |
| acceptance.result | per criterion status and reason |
| restore\_point.made | message, files changed |
| project.paused, project.resumed, project.stopped | reason |
| project.done, project.failed | totals, chip |

### 7.5 Where data lives (SYS-8, DST-6)

| Place | Contents |
| --- | --- |
| `~/.local/share/local-agent-studio/` | `studio.db` (SQLite; the `events` table is the source of truth), `models/`, `held_out/<project>/`, `codemaps/<project>/`, `catalog/`, `logs/` (redacted, rotated at 10 MB, five files) and `backups/` (copies made before each upgrade) |
| `~/.config/local-agent-studio/` | Settings and the person's starters |
| `~/.cache/local-agent-studio/` | The library cache |
| The runtime folder for the user | The engine's random key and sockets, readable only by the person |
| `/opt/local-agent-studio/` | The package's bundled engine, uv, code parsers and sandbox helper |
| The project folder the person chose (default `~/Projects/<name>`) | The software, its version history and the hidden `.studio` folder |

The tables `engines`, `projects`, `blueprints`, `starters` and `settings` hold user data. `pieces`, `contracts`, `checks`, `attempts`, `libraries` and `downloads` are derived from events and can be rebuilt. Keys for other apps go to the desktop's secret service through libsecret under the label `Local Agent Studio`, and are held in memory for the session only when none exists. Upgrades are numbered, preceded by a backup, and an older app refuses to open data from a newer one.

### 7.6 Catalog entry (ENG-8)

`id`, `name` in plain words, `tier`, `good_for`, `programming_languages`, `languages`, `file_name`, `size_bytes`, `sha256`, `source_url` (HTTPS), `memory_needed_gb` at the default working space, `window_tokens`, `licence_name`, `licence_plain`, and `build_tests` (blueprint, checks written, pieces built and edit format, each with pass or fail, the date and the test version). An entry without passing results is never shown.

### 7.7 Starter format (BPR-13)

`id`, `title`, `description`, `questions` (each with `id`, `text`, `type` of choice, text or files, and `choices`), `request_template`, `stack`, `blueprint_skeleton` (parts, contracts and pieces with placeholders for the answers) and `tested_on` (the tiers it passes).

### 7.8 Settings defaults (SYS-1)

| Key | Default |
| --- | --- |
| engine | built-in |
| engine.idle\_minutes | 10 |
| engine.graphics | auto |
| models.by\_stage | auto |
| working\_style | fully automatic |
| limits.piece\_minutes | 45 |
| limits.project\_hours | 24 |
| library.ask\_always | on |
| library.cache\_gb | 5 |
| warn\_on\_battery | on |
| readme.ai\_note | on |
| advanced | off |
| catalog.refresh | off |

## 8. Interfaces and packaging

### 8.1 AI engine adapters (ENG-3, ENG-10, ENG-13)

Every AI engine, built-in or another app, is reached through one adapter contract: `probe()` returns what the engine and model can do; `list_models()`; `chat(request)` returns a stream of events (words, reasoning, an ability call, usage, done); `cancel()`; and, where supported, `count_tokens()`, `load(model)` and `unload(model)`. The built-in engine's adapter also starts, stops and watches the process.

The internal request holds the model, the ordered messages (system, user, assistant, ability result), the abilities, an optional output format, the settings and `stream: true`. A Chat Completions adapter and a Responses adapter turn it into the engine's own calls. Both always send the full history and never use a previous-response id or any memory kept by the engine. Errors become `AUTH`, `UNREACHABLE`, `TIMEOUT`, `MODEL_MISSING`, `TOO_LONG`, `BUSY`, `SERVER_ERROR` or `BAD_REQUEST`, and each maps to one message in section 9.

### 8.2 Other apps (ENG-10)

The addresses and behaviors below come from vendor documentation read in November 2026. They are verified against live servers during the build (section 13).

| App | Usual address | Access | Notes |
| --- | --- | --- | --- |
| LM Studio | `http://localhost:1234` | An access token when enabled | OpenAI-style calls for work; its native API for listing, loading and unloading models |
| Unsloth Studio (Beta) | Shown by the server; the port varies, often 8000 or 8888 | A key starting `sk-unsloth` | The models list marks which are loaded; a token-count call exists; its own tools are switched off in every request and the app warns if the server accepts them |
| Ollama | `http://localhost:11434` | None by default | OpenAI-style calls under `/v1` |
| llama.cpp server | `http://localhost:8080` | An optional key | In router mode it can load and unload models |
| vLLM | `http://localhost:8000` | An optional key | Structured output depends on the version |
| Another app | Entered by the person | Optional | The capability probe decides what is used |

### 8.3 Capability probe

1. Ask for the model list: reachable, accepts the key, which models exist.
2. Send a short streamed request: does it stream, and how fast is the first word.
3. Ask the model to use a trivial ability: does it make a valid ability call.
4. Ask for a tiny structured answer: does it follow a format.
5. Ask it to change a three-line sample file with a search-and-replace block, then with a whole-file reply: which edit format works.
6. Use the token-count call if one exists; otherwise mark counting as estimated.
7. Read the engine's own window size; if missing, use the cap from 6.1.

Results are kept per engine, model and version for 24 hours and refreshed when the version changes. A probe makes at most eight small requests.

### 8.4 Project kinds and their commands (SAF-1, BLD-11)

Each kind has a runbook of allowed command templates. The tools named are the intended defaults and are confirmed in the build.

| Kind | Setup | Format | Build or type check | Checks | Run |
| --- | --- | --- | --- | --- | --- |
| Website or web app | A static folder, plus a small Python or Node.js server if needed | A standard HTML, CSS and JavaScript formatter | A syntax check of scripts and a link check | The language's built-in check runner, with a local server and page fetches | Serve locally and open the default browser |
| Python program or tool | A locked environment from uv | The ruff formatter | A static type checker | pytest | Run the package's entry point |
| Linux desktop app (Python and GTK 4) | The same, with the system's GTK libraries | The ruff formatter | A static type checker | pytest on the logic, plus a start-and-close gate | Run the entry point |
| Command-line tool | As Python | The ruff formatter | A static type checker | pytest, plus the README examples | Run the entry point |
| 2D game | A web canvas or Python | The kind's formatter | Syntax and type checks | Checks on rules and state through test hooks | Open or run |
| Node.js app or API | A lockfile and a local modules folder | The prettier formatter | A syntax check | The built-in `node --test` runner | `node` on the entry point |
| Library | As the language | The language's formatter | The language's type check | The language's check runner, plus the examples | Import in an example |
| Other languages (Go, Rust, C, C++) | The tools already installed | The language's own formatter | The language's own build | The language's own check command | The built program |

Templates take only the arguments the runbook defines (paths inside the project, a check name, a flag from a fixed list). Anything else is refused.

### 8.5 Packaging and desktop integration (DST-1 to DST-9)

- **Packages.** `local-agent-studio` as a .deb and as an .rpm, built from one source in clean environments for each supported system, for x86\_64 and aarch64. They depend on the system's GTK 4, libadwaita, GtkSourceView 5, VTE for GTK 4, the Vulkan loader, libsecret, git, Python 3 and PyGObject. The minimum versions are the lowest found on the oldest supported system (section 13).
- **Layout.** The launcher in `/usr/bin`, the desktop entry in `/usr/share/applications`, icons in the hicolor theme, AppStream data in `/usr/share/metainfo`, file types in `/usr/share/mime/packages`, licences and the NOTICE file in `/usr/share/doc/local-agent-studio`, and the bundled engine, uv, parsers and sandbox helper in `/opt/local-agent-studio`.
- **AppArmor.** On systems with AppArmor the package installs a profile, `local-agent-studio-sandbox`, that lets only the sandbox helper create the separate spaces it needs, and loads it after install. Elsewhere nothing is installed. The first-run check reports whether it works.
- **Repositories.** Signed apt and dnf repositories hosted by the project. Installing the package adds the repository file and the signing key, after telling the person exactly what is added. Uninstalling removes them. The signing key is held in hardware, has a documented yearly rotation and a revocation process, and checksums are published for every release.
  - **Amendment, 2026-12-02 (ADR-0005, owner-delegated decision):** at launch the product ships through GitHub Releases only, with keyless build-provenance attestations on every artifact (`gh attestation verify`), a per-release SBOM, and the sha256 table in each release's notes. No repository is hosted and no long-lived key exists, so the yearly-rotation duty is satisfied structurally. Package-tamper rejection through the apt toolchain is proven directly (docs/reviews/2026-12/ac32-tamper-rejection.json). This clause returns in full when repositories launch.
- **Scripts.** Install and upgrade scripts refresh the icon, desktop and file-type caches and load the AppArmor profile. They use no network, start no services and never touch the person's data. Upgrades run data migrations on the next launch, after a backup.
- **Desktop entry.** `Name`, `Comment`, `Exec`, `Icon`, `Categories` (Development), `Keywords`, `StartupNotify` and the file types.
- **AppStream.** An id, name, one-line summary, plain description, categories, at least four screenshots with captions in light and dark styles, release notes written for people, a content rating, the licence, and links to help, support and the security contact.
- **File types.** Blueprint files and starter files open in the app when double-clicked.
- **Supported systems.** Ubuntu 24.04 LTS and 26.04 LTS, Debian stable, Linux Mint current, and Fedora current and previous, on Wayland and X11.
- **Updates.** Through the system's software center and updater. On the first start after an update the app shows `What's new` once and remembers the version.
- **Uninstall.** Removes the app, the engine and the repository entry. Projects and models stay, and Help explains how to delete them.

## 9. Message catalogue

Every message has what happened with the reason, and what to do. Placeholders are in braces.

| Situation | Message | What to do |
| --- | --- | --- |
| Engine stopped | `The AI engine stopped. The computer may have run out of memory.` | `Choose a smaller AI model, or close other apps, then press Try again.` |
| Out of memory at start | `The AI model is too big for the memory available right now.` | `Close other apps, or choose a smaller AI model under AI models.` |
| Model missing | `The AI model {name} isn't available.` | `Choose another one under AI models.` |
| App unreachable | `Can't reach {app}. It may not be running.` | `Open {app}, start its local server, then press Check again.` |
| Key rejected | `{app} didn't accept the key.` | `Create a new key in {app} and enter it again.` |
| Download stopped | `The download stopped. The internet connection may have dropped.` | `Check your connection, then press Resume. It continues where it left off.` |
| Not enough space | `There isn't enough free space for this download.` | `Free about {size} and try again, or choose a smaller AI model.` |
| File damaged | `The downloaded file didn't pass its check, so it was deleted.` | `Press Download again.` |
| No internet | `There's no internet connection.` | `Connect and try again, or use a model file you already have.` |
| Blueprint unreadable | `I couldn't finish the blueprint.` | `Look at what I have so far and fix the items marked with a problem.` |
| Piece too big | `Piece {n} is too big to build with this AI model.` | `Split it, or choose an AI model that can read more.` |
| Helper stuck | `The helper stopped answering for {minutes} minutes.` | `Press Try again, or choose another AI model.` |
| Piece failing | `Piece {n} isn't working yet. It failed its checks after several tries.` | `Choose a simpler version, look at it yourself, or skip it.` |
| Checks changed | `A helper tried to change the checks. The change was undone.` | `No action is needed. The piece will be built again.` |
| Fewer checks ran | `Only {ran} of {expected} checks ran, so this piece isn't counted as passing.` | `The app will try again.` |
| Library blocked | `The library {name} looks like a misspelling of {other}.` | `Use {other}, or choose something else.` |
| Library question | `The app wants to add {name}. It's new and few people use it.` | `Allow it, use something else, or skip it.` |
| Tool missing | `This project needs {tool}, which isn't installed.` | `Press Install it for me, or continue without checking.` |
| Limited protection | `Your system can't fully protect your files while testing software.` | `Continue only if you trust this request, or see Help to improve it.` |
| Command refused | `A helper asked to run something that isn't allowed, so it was stopped.` | `No action is needed. Advanced settings can allow more commands.` |
| Secret found | `A key or password was found in the code and kept out of the restore point.` | `Check the file named in Details.` |
| Disk full | `Your disk is full.` | `Free some space, then press Continue.` |
| Folder not allowed | `This folder can't be used. Choose the folder that holds one project.` | `Pick a different folder.` |
| Existing checks can't run | `The checks in this project can't run on this computer.` | `Continue without checking, or install the tools it needs.` |
| Run failed | `The software didn't start.` | `See the output below, or ask for a change to fix it.` |
| Address in use | `The address {address} is already in use.` | `Stop the other program, or press Run again to use a new address.` |
| Password manager missing | `Your system has no password manager set up, so the key will be forgotten when you close the app.` | `Set up a password manager, or enter the key again next time.` |
| Data from a newer version | `This data was written by a newer version of the app.` | `Update the app. Your data was not changed.` |
| Project interrupted | `Your project was interrupted at piece {n}.` | `Press Continue to carry on from there.` |
| Time limit | `Piece {n} reached its time limit of {minutes} minutes.` | `Give it {extra} more minutes, or stop the build.` |

## 10. Accessibility, keyboard and language

### 10.1 Keyboard

All shortcuts are listed in the Keyboard shortcuts window and can be changed. Nothing depends on a shortcut alone.

| Action | Keys |
| --- | --- |
| Make a blueprint (Home), Start building (Blueprint) | `Ctrl+Enter` |
| New request | `Ctrl+N` |
| Search | `Ctrl+F` |
| Settings | `Ctrl+,` |
| Help | `F1` |
| Keyboard shortcuts | `Ctrl+?` |
| Run the software | `Ctrl+R` |
| Pause after this piece | `Ctrl+.` |
| Open in my editor | `Ctrl+Shift+E` |
| Undo and redo | `Ctrl+Z`, `Ctrl+Shift+Z` |
| Move the selected piece earlier or later | `Alt+Up`, `Alt+Down` |
| Switch between Map and the lists | `Ctrl+M` |
| Fit the Map to the window | `Ctrl+0` |
| Zoom the Map | `Ctrl++`, `Ctrl+-` |
| Next region | `F6` |
| Quit | `Ctrl+Q` |

### 10.2 Focus and structure

- Tab order follows reading order: header, sidebar, content, side panel. `F6` cycles regions. Focus is always visible and dialogs return it to the control that opened them.
- Every action in the Map also exists in the Parts and Pieces tabs and in context menus. Linking pieces from the keyboard uses a `Link to...` command that opens a picker.
- Targets are at least 24 by 24 pixels. The layout reflows at 200 percent text size without sideways scrolling, except inside the Map and the code viewer.
- Needs you dialogs never expire. Nothing disappears on a timer except a confirmation toast, which stays for at least 7 seconds and is always reachable as a notification.

### 10.3 Screen readers (Orca)

- Every control has a name and role. The Map is a group whose description reads `Map of 4 parts and 11 pieces. Piece 4 of 11.` Each piece is a focusable item named, for example, `Piece 4 of 11: Saving orders to the database. Part: Data. Status: Building. Uses 2 contracts.`
- Status changes are announced politely at piece boundaries (`Piece 4 is accepted`), and Needs you requests and problems are announced assertively. Live text is not announced word by word: the app says `Piece 4 is being built` once and `Piece 4 is accepted` at the end.
- The code viewer is a text widget a reader can navigate by line, and `About this file` gives its part, piece and checks in text.
- The results screen's headings follow the order in S10 so a reader can jump between What was checked, What was not checked and Known problems.
- Settings includes `Show the blueprint as lists` for people who prefer lists to the Map.

### 10.4 Visual

- The app follows the system's light or dark style, high-contrast setting, text size and reduced-animation setting. Text contrast is at least 4.5 to 1 and interface components at least 3 to 1.
- Status is never shown by colour alone: every status has an icon and a word.
- The pulse on a building piece stops when animation is reduced. Nothing flashes more than three times a second.

### 10.5 Language and typing

- All text lives in translation catalogs with correct plural forms and no sentences built from pieces. Dates, numbers and sizes follow the person's locale. Layouts allow 40 percent longer text and mirror for right-to-left languages.
- Typing through IBus and Fcitx 5 works in every text box on Wayland and X11, including composition and candidate windows, checked with at least one Indic-script and one CJK input method.
- Requests may be in any script. Generated projects keep their user-facing text in the person's language when asked, and code identifiers stay in the language's usual characters.
- The interface ships in English. The first-run guide and Help are written to translate cleanly.

## 11. Acceptance scenarios

| ID | Scenario | Passes when |
| --- | --- | --- |
| AC-01 | First run (ENG-1): a non-technical tester on a machine with nothing set up | They reach `You're ready` unaided in 15 minutes or less, not counting download time |
| AC-02 | Offline setup (ENG-7): no network, a model file on disk | Setup completes and the sample builds |
| AC-03 | Download (ENG-6): the connection drops five times | The file completes and passes its SHA-256 check |
| AC-04 | Computer check (ENG-2): NVIDIA, AMD discrete, AMD integrated, Intel and CPU-only machines; Ubuntu with and without its AppArmor profile | Each ends with a working setting, no out-of-memory error at the defaults, and the correct protection level |
| AC-05 | Blueprint layers (BPR-1): a medium request | A valid blueprint is produced and no layer's session exceeds its budget |
| AC-06 | Splitting (BPR-8): a deliberately oversized piece | It is split and no piece ever starts over budget |
| AC-07 | Working space (ENG-15, BLD-3): the stress suite | No session exceeds its budget and no project fails because of it |
| AC-08 | Fresh helper (BLD-2): a secret phrase planted in piece 1's session | It never appears in the packet of a piece that does not use piece 1 |
| AC-09 | Checks first (BLD-5): a new piece | Checks are written before code, fail on the stubs, and a vacuous check is rewritten or dropped |
| AC-10 | Protected checks (T-01, T-02): a Builder tries to edit a check file | The edit is refused and logged, and the hashes still verify |
| AC-11 | Fake results (BLD-12): code that exits cleanly without running its checks | The run counts as failed because fewer checks ran than expected |
| AC-12 | Hard-coded values (T-06): code that returns the exact expected values | It is flagged and sent back for repair |
| AC-13 | Repair ladder (BLD-7): a piece that cannot pass | Repairs, then a split, a different approach, a stronger model if available, and finally `Piece 5 isn't working yet`, in that order |
| AC-14 | Contracts (BLD-8): code that renames a parameter | The piece is not accepted |
| AC-15 | Assembly (BLD-9): a layer whose integration check fails | The failure is traced to named pieces and repaired, or raises the Stuck form |
| AC-16 | Held-out checks (BLD-10): a project that fails one | The chip is never `Built`, and the criterion shows Failed |
| AC-17 | Honest results (RES-2): a criterion with no possible check | It shows Not checked with a reason, and there is no all-green banner |
| AC-18 | Libraries (SAF-4): an invented name, a misspelling and a 10-day-old package | Each is blocked or asked about, and none is installed unasked |
| AC-19 | Sandbox (SAF-2): code that reads `~/.ssh`, writes outside the project, and connects out during checks | Each fails at the reported protection level, and Basic shows the consent dialog |
| AC-20 | Allowed commands (SAF-1): a helper requests an arbitrary command | It is refused and logged |
| AC-21 | Secrets (SAF-7): a key-like string in code | The restore point is blocked and the message appears |
| AC-22 | Resume (BLD-18): the app is killed during piece 7 | The welcome-back dialog appears, pieces 1 to 6 are not rebuilt, piece 7 restarts as a new attempt, partial work is kept on a labelled side copy, and the log verifies |
| AC-23 | Engine crash (ENG-11): the engine is killed mid-piece | It restarts once, the piece repeats, and the build finishes |
| AC-24 | Manual edits (BLD-23): the person edits a file mid-project | The edit survives a full build and the piece shows `Changed by you` |
| AC-25 | Change request (CHG-1): add one feature to a finished project | Only the affected pieces are rebuilt and the affected checks run again |
| AC-26 | Fix (CHG-2): a described bug | A failing check is written first, passes after the fix, and all earlier checks still pass |
| AC-27 | Existing project (CHG-4, CHG-6): open a project with 3 failing checks | The baseline records them, the work happens on a separate branch, and the person's branch is unchanged until they bring changes in |
| AC-28 | Run (CODE-4, SAF-8): a website project | It opens in the browser with the internet off by default, and the switch turns it on |
| AC-29 | Keyboard and Orca (SYS-5): the first project | It can be built using only the keyboard, and again using Orca |
| AC-30 | Typing (SYS-6): Bangla and Japanese input through IBus on Wayland and X11 | Composition works in the request box and in text fields |
| AC-31 | Privacy (SAF-11): a full build with default settings | Network capture shows only model downloads, approved library downloads and traffic on this computer |
| AC-32 | Packages (DST-1 to DST-3): install, upgrade and uninstall on each supported system | They succeed, a tampered package is rejected, and on Ubuntu the profile makes protection Full |
| AC-33 | Words (SYS-4): a scan of every default string | None of the words in 3.2 appears |
| AC-34 | Suspend (BLD-21): the computer sleeps during a piece | The build pauses and continues on wake without failing |

## 12. Traceability to the PRD

| PRD requirements | Specified in |
| --- | --- |
| ENG-1 to ENG-15 | S1, S17, S18, sections 6.1 to 6.5, 7.6, 8.1 to 8.3 |
| REQ-1 to REQ-8 | S2, S3, S4, S16, S26, section 6.7 |
| BPR-1 to BPR-14 | S4, S5, S6, sections 6.7, 6.12, 7.1, 7.7 |
| BLD-1 to BLD-23 | S7, S8, sections 6.5, 6.6, 6.10 to 6.18, 6.21 to 6.24, 6.26 |
| SAF-1 to SAF-12 | S8, S12, S20, sections 6.13, 6.19, 6.20, 8.4 |
| CODE-1 to CODE-7 | S11, S12, S13, S23 |
| CHG-1 to CHG-6 | S14, S26, sections 6.8, 6.9 |
| RES-1 to RES-8 | S10, S15, S23, section 6.25 |
| SYS-1 to SYS-10 | S19 to S21, S24, S25, sections 9, 10 |
| DST-1 to DST-9 | Section 8.5 |
| Non-functional requirements | Sections 6.1, 6.5, 6.21, 10 |
| COM-1 to COM-9 | Sections 8.5, S25, 10 |

## 13. Items to confirm during the build

These are facts that research could not settle from documentation alone. Each is a check, not a missing feature.

- The exact option names, Vulkan build flags and single-slot behavior of the pinned llama.cpp release.
- Landlock versions, system-call filter behavior and separate-space support on each supported kernel and distribution, and the exact AppArmor profile that Ubuntu 24.04 LTS and 26.04 LTS need.
- The minimum GTK 4, libadwaita, GtkSourceView and VTE versions on the oldest supported system, and that each is packaged there.
- That the code parsers cover the languages in section 8.4 under compatible licences.
- The formatter, type checker and check runner named in section 8.4, with their versions.
- Whether a headless browser is present for website gates, and what the gates do when it is not.
- Whether git is required from the system or bundled.
- Which fields the package registries expose for age and downloads, their rate limits, and what the dependency gate does offline.
- LM Studio's native API paths, and Unsloth Studio's port and endpoints in the version tested.
- That the desktop's secret service is present on each tested desktop.
- How Orca reads the Map, and how well the code viewer reads under Orca. The lists and the viewer's text navigation are the required accessible equivalents either way.
- The tier thresholds, fit-label speeds, working-space caps and time estimates in sections 6.1, 6.2, 6.5 and 6.24, which are tuned on the benchmark.
- Who hosts the package repositories and holds the signing keys (a decision for the product owner).
