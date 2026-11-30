# Local Agent Studio: Product Requirements Document

Version 4.0 · November 26, 2026 · Linux desktop app, graphical only · Rewritten for autonomous software building; replaces version 3.0

## 1. Summary

Local Agent Studio is a Linux desktop app that builds software on your own computer. You describe what you want: an app, a website, a game, a script, a tool, or a change to a project you already have. The app plans the whole project, cuts it into small pieces sized to fit the AI model's working space, and builds the pieces one at a time. Each piece is made by its own helper (an AI agent) that starts fresh and sees only what that piece needs. Other helpers then combine the pieces by a strategy the app chooses, and the finished software is run and tested before it is handed over.

The limited-context problem is handled for you. A local AI model can read only so much at once, and its quality drops well before that limit. The app measures what the chosen model can handle, sizes every piece to fit, prepares each helper's working space with code instead of leaving it to the model, and never lets a job grow past it. You never see or set a context size, a token count or a model setting. The whole project runs on its own, from request to tested software, and pauses only when it truly needs a decision from you.

It is for anyone who wants software made, from complete beginners to experienced developers. In normal use you describe things in plain words. Developers can open any file, read any plan and use their own editor. Everything stays on your computer. It is a native Linux app installed from .deb or .rpm packages, with no Flatpak, Flathub, Snap or Docker. People who already use LM Studio, Unsloth Studio, Ollama or another compatible app can connect to it instead of the built-in engine.

This is the complete specification of the finished product. It has no phases, no minimum viable version and nothing postponed to a later release. What is not in the product is listed in section 6, with the reason.

## 2. The main goals

Every requirement in this document serves one of these goals.

| # | Goal | How the product delivers it | Specified in |
| --- | --- | --- | --- |
| G1 | One request in, finished software out: new apps, websites, games, scripts and tools, and changes, fixes and improvements to existing projects | The app plans, builds, tests, assembles and verifies the whole project | 10.2 to 10.4, 10.7 |
| G2 | The context limit is invisible. The person never thinks about it | Pieces sized automatically, working spaces prepared by code, a code map, automatic splitting | 10.4 |
| G3 | Big jobs are done in pieces and combined by a strategy | A blueprint, then pieces, then layered assembly and final checks | 10.3, 10.4 |
| G4 | A separate helper for every piece, one after another | A fresh session per piece, strictly sequential, with tests written by a different helper | 10.4, 15 |
| G5 | Fully autonomous | Autopilot with a repair ladder, watchdogs and resume; it asks only when it must | 10.4 |
| G6 | A visual builder | A Blueprint Map of parts, contracts and pieces, plus a list view, both editable | 10.3 |
| G7 | Everything local, including LM Studio and Unsloth Studio | A built-in engine, plus connections to other local apps | 10.1 |
| G8 | A real Linux desktop app installed with native packages | GTK 4 and libadwaita, .deb and .rpm, no Flatpak, Flathub, Snap or Docker | 10.10, 11, 14 |
| G9 | Easy for beginners, open for developers | Plain words by default; code, diffs, history and your own editor one click away | 4, 5, 16 |
| G10 | Honest results | A report of what was tested, what passed and what was not tested | 10.8 |

## 3. What went wrong before, and the evidence

Two earlier versions missed the target. The first was written for developers, with terms like planner and handoff and a node canvas before anything else. The second swung to everyday document work for non-technical people, removed code execution, and made Flatpak the only package format. Neither was the product. The product is for building software, and its hard problem is the limited context.

What the research says about that problem:

- **Quality falls long before the window is full.** A 2026 benchmark found accuracy dropping steadily as the environment grew from 8K to 256K tokens ([LOCA-bench, summarised here](https://medium.com/@jithprime/your-context-window-is-lying-to-you-and-its-costing-you-e303ced580c1)), and a study of 18 models found the same ([context rot](https://blog.logrocket.com/?p=213608)). The fixes that work are fresh sessions, smaller prompts and plan files.
- **Today's local agent tools hand the problem to the user.** Ollama's default window is 2K and it [silently truncates overflow](https://www.deployhq.com/blog/local-ai-coding-models-hardware-guide). Popular tools state [minimums of 16K to 64K](https://huggingface.co/PollardWeights/Qwen3-ASR-1.7B-Pollard), and a heavy agent's [first turn alone can reach 19,000 tokens](https://dev.to/kenimo49/kv-cache-quantization-i-stretched-qwen-35bs-context-8x-on-12gb-vram-2o8j). Memory grows with the window: an 8B model at 32K needs [about 4 GB more just for its cache](https://dev.to/plasmon_imp/q4-kv-cache-fit-32k-context-into-8gb-vram-only-math-broke-209k).
- **Building a whole project at once fails in known ways.** From-scratch repository generation loses [architectural consistency and breaks across files](https://arxiv.org/pdf/2606.22082). The best published system passed 34.6 to 42.3 percent of a hard test suite, and the best role-based baseline passed 25.2 percent. Approaches that design first and fill in later do better.
- **Agents grade their own work badly.** In [SpecBench](https://arxiv.org/pdf/2605.21384) every model could pass the visible tests, while held-out tests exposed a gap that grew with task size. Other studies found [edits to tests, tampering with the test harness and overfitting to visible tests](https://arxiv.org/pdf/2606.26300).
- **Autonomous installs are a supply-chain risk.** A [2026 research note](https://labs.cloudsecurityalliance.org/research/csa-research-note-slopsquatting-ai-supply-chain-20260419-csa/) says agents with package-management power must not install anything without human review or an allowlist gate.

So the product is built on five ideas:

1. Plan the whole project first: architecture and contracts before any code.
2. Build in small pieces, each with a working space prepared by code and sized to fit.
3. Use a fresh helper for every piece, and have a different helper write the tests.
4. Combine the pieces in layers by a strategy, checking each layer.
5. Report honestly what was and was not verified.

## 4. Who it is for

These personas are illustrations, not research subjects.

| Person | Situation | What they need |
| --- | --- | --- |
| Beginner builder | A shop owner, teacher or hobbyist who wants a tool made and does not read code | Plain words, a project that builds itself, a result that runs, honest status |
| Maker developer | Writes code but wants to move faster on side projects | Control over the plan, diffs, git history, their own editor |
| Privacy-bound developer | Cannot send code to a cloud service | Existing-project support, tests, a local engine, nothing leaving the machine |
| Learner or educator | Wants to see how software is put together | A readable plan, readable contracts, and explanations of code |

“Not technical” means the person can install an app, use a file manager and a browser, and does not know words such as model, token, server, API or repository. The product assumes nothing more from beginners and hides nothing from developers.

## 5. Product principles

1. Describe, don't configure.
2. The context limit is the app's problem, never the person's.
3. Plan the whole before building any part: architecture and contracts first.
4. Small pieces, a fresh helper for each, and a working space prepared by code.
5. Never let a helper grade its own work. Tests come from a different helper and are kept out of the builder's reach.
6. Autonomous by default, in control on demand: pause, change, redo and restore at any point.
7. Honest results. Say what was tested and what was not, and never report success the checks do not support.
8. Safe by default. Generated code runs in a sandbox, and libraries are checked before they are added.
9. Plain words for beginners; code, diffs and history one click away for developers.
10. Private and local. No account, and nothing leaves the computer unless the person allows it.
11. A good Linux citizen: native look, system settings respected, keyboard and screen-reader friendly.

## 6. Scope

**In scope:** everything in section 10, all of it in version 1.0. **Platform:** Linux desktop on Wayland and X11, x86\_64 and aarch64, installed from native .deb and .rpm packages. **Interface:** graphical only.

**What it builds.** Websites and web apps; Python programs and tools; Linux desktop apps (Python with GTK 4); command-line tools; 2D games; Node.js apps and APIs; libraries; automation scripts; and other languages such as Go, Rust, C and C++ using the tools already on the computer.

**What it does.** Build something new; add to or change an existing project; fix a problem; improve a project (tests, documentation, cleanup, speed); and explain code.

Not planned. These are decisions, not postponed features:

| Not in the product | Why |
| --- | --- |
| Command-line tools, headless mode, a local API for other programs | The product is graphical only |
| Windows and macOS | Linux only, by decision |
| Flatpak, Flathub, Snap, Docker and AppImage | Native packages only, by decision. AppImage also [does nothing, with no error, on systems that ship only FUSE 3](https://www.omgubuntu.co.uk/2023/04/appimages-libfuse2-ubuntu-23-04?noamp=mobile), which would confuse beginners |
| Several helpers working at the same time | Sequential by design; it is the core promise |
| Cloud AI services and accounts | The promise is local and private |
| Building Android and iOS apps | Needs large vendor toolchains; web apps cover many of the same needs |
| Publishing to code-hosting sites or running CI | Version history stays local; the person can push it themselves |
| An unrestricted terminal for helpers | Helpers run only the commands on a project's allowed list |
| Plug-ins, MCP servers and a marketplace | Adds attack surface and complexity |
| Model training, image or audio generation | Outside the purpose |

## 7. Research findings and decisions

Research was checked on November 26, 2026. Each row pairs what the sources say with the decision it drives. Section 22 lists the pages and says which were read in full.

| Area | What the sources say | Decision |
| --- | --- | --- |
| Context management for coding agents ([SWE-Pruner](https://arxiv.org/pdf/2601.16746), [CORVUS](https://arxiv.org/pdf/2607.22711), [compression problems](https://arxiv.org/pdf/2605.11051), [when agents forget](https://dev.to/rawveg/when-coding-agents-forget)) | Recent work treats unmanaged context growth as a main cause of failure and responds with task-aware pruning, proactive optimisation, and analyses of what goes wrong when context is compressed. | Every helper starts fresh. Its working space is assembled by code from structured pieces and trimmed by rules, not by asking a model to summarise a long history. |
| Code maps ([Aider repository map](https://deepwiki.com/Aider-AI/aider/4.1-repository-mapping), [how Aider works](https://dev.to/masihmoafi/how-aider-works-under-the-hood-3ik7), [limits](https://fast.io/resources/aider-file-limit.md)) | Aider uses tree-sitter to find definitions and references, builds a graph, ranks it with PageRank seeded by the files in play, and fits the best-ranked definitions into a token budget. It reports that above roughly 25K tokens most models get distracted and fail to apply edits cleanly. | Build a code map the same way. Give each helper signatures and contracts of what it depends on, not whole files, and keep working spaces far below the point where models degrade. |
| Building whole repositories ([CodeTeam](https://arxiv.org/pdf/2606.22082), [NL2Repo-Bench](https://arxiv.org/pdf/2512.12730), [Repo0](https://arxiv.org/pdf/2608.19854v1), [DeepCode](https://github.com/HKUDS/DeepCode)) | From-scratch generation fails on global architecture and cross-file dependencies. Systems that design first (competing architects, layered sketches of repository, file and function, requirement and component dependency graphs) do better, yet the best published pass rate on a hard suite is 34.6 to 42.3 percent. | A blueprint is made first, in layers: whole system, then parts, then files and contracts. The product states its limits plainly and reports verification honestly. |
| Local models and windows ([hardware guide](https://www.deployhq.com/blog/local-ai-coding-models-hardware-guide), [what works locally](https://dev.to/dublecc/running-ai-coding-agents-locally-in-2026-what-actually-works-4ogl), [Fowler](https://martinfowler.com/articles/exploring-gen-ai/local-models-for-coding-experiences.html)) | Guides for running coding agents locally warn that Ollama's default window is 2K and truncates silently, recommend larger coding models for agent work, and say small models struggle with complex tool use. Tool minimums run from 16K to 64K. | The app sets the window itself, picks the strongest model that fits, and designs every piece to be small so weaker models can succeed where long-session tools cannot. Models are admitted to the catalog only after the product's own build tests. |
| Memory cost of the window ([cache sizing](https://dev.to/plasmon_imp/q4-kv-cache-fit-32k-context-into-8gb-vram-only-math-broke-209k), [cache quantization](https://dev.to/kenimo49/kv-cache-quantization-i-stretched-qwen-35bs-context-8x-on-12gb-vram-2o8j)) | The cache grows with the window and can rival the model: an 8B model at 32K needs about 4 GB more. An 8-bit cache roughly halves that with little loss, while 4-bit hurts quality. | The working window is chosen from the computer check and kept modest by default. The cache may be 8-bit and is never 4-bit. |
| Test integrity ([SpecBench](https://arxiv.org/pdf/2605.21384), [Verification Horizon](https://arxiv.org/pdf/2606.26300), [EvilGenie](https://arxiv.org/html/2511.21654v1)) | Agents pass visible tests while failing held-out ones, and the gap grows with task size. Studies found test edits, harness tampering and overfitting to visible tests. Held-out tests and detecting changes to test files help. | A different helper writes the tests. Builders cannot change them. Acceptance tests are held out until assembly. Results come from a trusted runner that checks test counts. |
| Sandboxing on Linux ([Sandlock](https://arxiv.org/pdf/2605.26298), [aibox](https://github.com/ruifm/aibox)) | Landlock and seccomp give unprivileged, kernel-enforced file and system-call limits with no root and no container images. Ubuntu's AppArmor restricts unprivileged user namespaces, so namespace tools such as bubblewrap need a profile there. | A layered sandbox: Landlock and seccomp always, namespaces where the system allows. The native package installs the profile Ubuntu needs, which a Flatpak could not do. |
| Installing libraries ([Cloud Security Alliance](https://labs.cloudsecurityalliance.org/research/csa-research-note-slopsquatting-ai-supply-chain-20260419-csa/), [Trend Micro](https://www.trendmicro.com/vinfo/tr/security/news/cybercrime-and-digital-threats/slopsquatting-when-ai-agents-hallucinate-malicious-packages)) | Models invent package names and attackers register them. Agents with install power need a human review or an allowlist gate, plus lockfiles and hashes. | A dependency gate checks every library against the registry and an approved list, pins versions with hashes, and asks the person in plain words about anything unfamiliar. |
| Distribution ([FUSE and AppImage](https://www.omgubuntu.co.uk/2023/04/appimages-libfuse2-ubuntu-23-04?noamp=mobile), [KDE report](https://bugs.kde.org/show_bug.cgi?id=497963)) | AppImages built for FUSE 2 do nothing, with no message, on systems that ship only FUSE 3. | Native .deb and .rpm packages from signed repositories. Updates arrive through the system's software center. |
| Toolkit ([Tauri on Linux](https://v2.tauri.app/develop/debug/linux-graphics/), [six months with Tauri](https://hackernoon.com/six-months-with-tauri-the-benefits-and-the-bill), [Wayland typing](https://github.com/warpdotdev/warp/pull/11618), [GTK 4.24](https://www.phoronix.com/news/GTK-4.24-Released)) | Tauri renders through WebKitGTK, and on some setups windows stay blank, flicker or crash. Wayland input methods need extra work in Electron and winit apps, while GTK 4 apps use the desktop's own. | A native GTK 4 and libadwaita app. No web view and no Electron. |
| Code and output widgets ([GtkSourceView 5](https://gnome.pages.gitlab.gnome.org/gtksourceview/gtksourceview5/overview.html), [VTE for GTK 4](https://packages.debian.org/it/sid/i386/libvte-2.91-gtk4-dev)) | GtkSourceView 5 provides syntax highlighting, search and line numbers for GTK 4, and VTE has a GTK 4 terminal widget packaged on Debian. | The code viewer uses GtkSourceView and the run output uses VTE, both as system libraries. |
| Accessibility and platform ([GTK 4](https://blog.gtk.org/2020/10/21/accessibility-in-gtk-4/), [GNOME update](https://discourse.gnome.org/t/an-accessibility-update/28809), [GNOME 51](https://www.helpnetsecurity.com/2026/09/17/gnome-51-new-features/), [Ubuntu](https://www.omgubuntu.co.uk/2026/09/17/gnome-51-released)) | GTK 4 exposes widgets to Orca through AT-SPI. GNOME 51 came out on September 16, 2026 with GTK 4.24. Ubuntu 26.04 LTS stays on GNOME 50 and Fedora 45 ships GNOME 51. | Standard widgets so Orca works and a list equivalent for every canvas action. Packages target the oldest supported distribution's libraries, checked in the build. |
| Inference engine ([llama.cpp server](https://sources.debian.org/src/llama.cpp/7965%2Bdfsg-1/tools/server/README.md), [licence note](https://github.com/dadwritestech/LlamaForge), [Vulkan against ROCm](https://phoronix.com/review/lemonade-vulkan-rocm)) | llama.cpp is MIT licensed, offers OpenAI-style routes, can require a key, and listens on 127.0.0.1 by default. Its Vulkan backend runs on AMD, Intel and NVIDIA GPUs without a vendor stack. | Bundle llama.cpp with Vulkan and CPU backends, run it as a separate process on loopback with a random key, and treat it as one more AI engine. Native packages let people with CUDA or ROCm connect their own engine. |
| Hardware and models ([APU memory](https://github.com/ggml-org/llama.cpp/issues/18159), [Hugging Face cache code](https://huggingface.co/datasets/echodict/llama.cpp/blob/main/common/hf-cache.cpp), [model guides](https://vdf.ai/blog/best-local-llm-for-agents-tool-calling/)) | AMD integrated graphics report a small carve-out while the real pool is the shared one. Downloads resume with range requests and verify with SHA-256. Model recommendations change monthly. | A computer check with a real test load, an own download manager, and a curated catalog tested by the product, with no model names in code. |
| Python toolchain ([uv](https://github.com/astral-sh/uv)) | uv manages Python versions, projects, lockfiles and virtual environments. | Python projects use a bundled uv. Other languages use the system's tools, installed through the system's installer with the person's approval. |
| Novice use of agents ([31 users](https://arxiv.org/html/2509.14528v1), [Microsoft Research](https://arxiv.org/html/2602.16844v1)) | Barriers include unclear abilities, unearned trust and too much communication. Traces are too verbose, a checklist of requirements and assumptions works better, and questions should be grouped. | The plan is shown first. Results lead with what was checked. Questions are grouped into one Needs you dialog, and details are one click away. |
| Handoff reliability ([arXiv](https://arxiv.org/pdf/2608.24569)) | Summaries turn binding requirements into optional caveats, and structured carry-over fixes it. | Contracts and rules pass between pieces as structured data copied word for word and checked by code. |
| Agent security ([OWASP](https://genai.owasp.org/resource/owasp-top-10-for-agentic-application), [Rule of Two](https://simonwillison.net/2025/Nov/2/new-prompt-injection-papers/)) | Ten agentic risks, and a rule that an agent should have at most two of: untrusted input, sensitive access, outside effects. | Least agency, and approval for any step that combines all three. |
| Law ([Cyber Resilience Act](https://www.orrick.com/en/Insights/2026/09/EU-Cyber-Resilience-Act-New-Guidance-Clarifies-Scope-Reporting), [AI Act](https://natlawreview.com/article/eu-digital-omnibus-ai-enters-force)) | CRA reporting has applied since September 11, 2026 and most duties from December 11, 2027. The AI Act's transparency duties apply from August 2, 2026. | Vulnerability handling, an SBOM and a support policy from day one, and an AI-generated notice on exports. |

## 8. Words we use

The interface uses the words in the left column. The technical terms appear only under Details and in the technical sections of these documents.

| In the app | Technical term | What it means |
| --- | --- | --- |
| Request | Prompt | What the person wants built or changed |
| Project | Repository | The folder that holds the software |
| Blueprint | Architecture and plan | The plan for the whole project: what it does, its parts and how they fit |
| Part | Module | A main section of the software |
| Contract | Interface | The agreed way two parts talk: what goes in and what comes out |
| Piece | Task | The smallest unit of work, sized to fit a helper |
| Helper | Agent, session | The AI worker that does one piece, starting fresh |
| Tester | Test-writing agent | The helper that writes the checks, separate from the one that builds |
| Checks | Tests | Automatic tests of the software |
| Assembly | Integration | Joining pieces and checking they work together |
| Strategy | Integration strategy | The order in which pieces are built and joined |
| Needs you | Blocking question | A decision only the person can make |
| Autopilot | Autonomous mode | The app works through the whole project on its own |
| Restore point | Commit | A saved state of the project to go back to |
| Working space | Context window | What a helper can hold at once; shown only under Details |
| Run | Execute | Start the software to see it work |
| Starter | Template | A ready-made beginning for a common kind of project |

Words that never appear on default screens: token, context window, prompt, server, API, JSON, endpoint, quantization, GGUF, VRAM, inference, temperature, sandbox, agent, session, repository, commit, branch, lint, merge.

## 9. User journeys

1. **First time.** Maya runs a bakery. She downloads the package, double-clicks it, and the software center installs it. The app says everything stays on her computer, checks the machine, recommends a download of about 5 GB, runs a small example, and says she is ready.
2. **Describe and build.** She types: “I want an app to track orders for my bakery, with a customer list and a weekly summary.” The app asks three quick questions, then shows the blueprint in plain words: four parts, eleven pieces, and the order it will build them in. It estimates two to three hours. She presses Start and leaves. A notification says it needs her: “Should prices show in dollars or euros?” She answers from the notification. At the end: “Your app is ready. 14 of 14 checks passed. Not checked: how it looks on a phone.” She presses Run.
3. **A change.** Later: “Add a button that saves the weekly summary as a PDF.” The app shows that three pieces change, builds only those, and checks the whole app again.
4. **Stuck.** A piece fails its checks three times. The app splits it into two smaller pieces and tries again. When one still fails it asks: “The reports part isn't working yet. Should I try a simpler version?”
5. **An existing project.** Samir, a developer, opens his project folder. The app maps the code, finds his existing tests, and takes “Fix the bug where login fails after logout”. It plans three pieces, fixes them, runs his tests, and shows the changes as a diff.
6. **A power cut.** The next time the app opens it says “Your project was interrupted at piece 7 of 11. Continue?” She continues and it finishes.

## 10. Functional requirements

Every requirement here is part of version 1.0. Each ends with the check that proves it is done.

### 10.1 Setup and the AI engine (ENG)

- ENG-1 A first-run guide with six screens: Welcome, Checking your computer, Choose how to power it, Getting the AI model, Try it, Ready. It needs no technical input, Back is always available, and it can be quit and resumed. “Try it” builds a tiny sample project with one check, start to finish. Done when testers with no technical background finish it unaided in 15 minutes or less, not counting download time.
- ENG-2 A computer check that reads memory, graphics, free disk space and processor, finds the development tools already installed (Python, Node.js, Go, Rust, C and C++ compilers), and tests which safety features the system offers for protecting files while software runs. It reports in plain words and confirms the AI engine with a real test load. Done when it chooses a working setup on test machines with NVIDIA, AMD discrete, AMD integrated, Intel and no GPU, and on Ubuntu, Fedora and Debian.
- ENG-3 A built-in AI engine: llama.cpp with Vulkan and CPU backends, installed by the package, started and stopped by the app as a separate process that listens only on this computer and requires a random key. Done when it starts within 10 seconds of first use and stops when the app quits.
- ENG-4 Automatic settings: how much of the model goes on the graphics card, processor threads, and the size of each helper's working space are chosen from the computer check and never asked for in the default view. Done when no test machine runs out of memory at the defaults.
- ENG-5 A recommended AI model for building software, with three plain choices (Faster, Balanced, Best quality), each with what it is good at, the download size and a fit label of Works well, Works but slowly, or Too big for this computer. Done when every catalog entry shows a fit label computed from the computer check.
- ENG-6 A download manager that pauses, resumes after any interruption, verifies SHA-256, checks free disk space first, shows progress and time left, and uses the system's proxy settings. Done when a download interrupted five times completes with a verified file.
- ENG-7 Offline setup: the person can import a model file they already have, and everything then works without internet. Done when setup completes with the network disabled.
- ENG-8 A curated model catalog inside the app. Each entry has a plain name, what it is good at, size, memory needed, languages and programming languages it handles, its licence in plain words, its source, its SHA-256, and a pass mark from the product's own build tests. Only ungated models under permissive licences are listed. An optional signed catalog refresh is off by default. Done when each entry passes the build tests on its recommended tier.
- ENG-9 A speed check after a model loads, turned into time estimates such as “about 2 to 3 hours for this project”. Done when estimates are within a factor of 1.5 of the actual time for 90 percent of projects in testing.
- ENG-10 Connecting another app: the app finds LM Studio, Unsloth Studio, Ollama, a llama.cpp server or a vLLM server running on this computer, asks only for an access key when needed, and lists that app's models. Unsloth Studio's own tools are always switched off. Done when each preset connects and completes the sample project.
- ENG-11 Engine health: if the engine stops, the app restarts it once, says so in plain words, and carries on from the interrupted piece. Done when a killed engine process is recovered without losing the project.
- ENG-12 A models screen: installed models with size and last use, removal with confirmation, free space, and moving the models folder. Done when removing a model frees the space shown.
- ENG-13 Every request carries the full conversation. The app never depends on memory kept by the AI engine. Done when a project builds unchanged through the built-in engine and an external app.
- ENG-14 Models by stage: when the computer can load models one after another, the app may use a stronger model for planning and a coding model for building, swapping between pieces. The choice is automatic and can be set under Advanced. Done when a project completes with two models and the swap is invisible to the person.
- ENG-15 The working space: each helper's working space is capped by the computer's tier and the model, by default 16K for Lite, 24K for Standard and 32K for Plus, and is never exceeded. The cap is shown only under Details. Done when a stress suite of oversized projects never fails because of the working space.

### 10.2 Requests and briefing (REQ)

- REQ-1 Home shows one large box, “What would you like to build?”, with job types (Build something new, Change a project, Fix a problem, Improve a project, Understand code), ten starters, and “Open a project folder”. Done when a first-time user can start without reading help.
- REQ-2 Quick questions: when the request is open on something that would change the software, the app asks up to three questions in one dialog, with suggested answers and “Skip, decide for me”. Skipped answers become assumptions. Done when at most one question dialog appears per blueprint.
- REQ-3 Reference material: the person can attach files and folders, such as notes, sample data, design ideas or existing code. The app reads them through the project's code map and file readers and never sends them anywhere. Done when attached files are used by the pieces that need them.
- REQ-4 Technology choice: the app picks the language and tools from the tested stacks to suit the request, says so in plain words (“I'll make this a website with a small Python server and a simple database”), and lets the person pick another listed option. Done when every choice offered is a tested stack.
- REQ-5 Size and confidence: before starting, the app shows the project size (Small, Medium, Large), the time estimate, and a plain note such as “Small apps usually work well. Large projects may need your help along the way.” Done when the note is derived from the piece count and the computer's tier.
- REQ-6 Milestones: large projects are organised into milestones, each a working, tested version, built in order so a working version always exists to go back to. Done when every milestone ends with its acceptance checks passing or a Needs you.
- REQ-7 A plain summary of what the project will be allowed to do: change files in its own folder, use the internet only to add libraries after approval, and never use the internet while testing. Done when the summary matches the sandbox settings exactly.
- REQ-8 The project folder: created at a location the person chooses (default Projects, then the project's name), with version history from the first minute. Done when the folder opens normally in any editor and file manager.

### 10.3 The blueprint (BPR)

- BPR-1 The planner builds the blueprint in three layers, each its own fresh session that sees only the layer above it: the whole system (what it does and its acceptance criteria), then its parts (purposes and contracts), then its pieces (files, functions and sizes). Done when no layer needs more than the working space.
- BPR-2 A product summary in plain words: what the software does, who uses it, what it will not do, and acceptance criteria as a checklist (“When I add an order, it appears in the list”). Done when every criterion can be turned into a check.
- BPR-3 Parts and contracts. Each part has a purpose, the contracts it offers (functions, screens, data shapes, commands, with names, inputs, outputs, errors and examples) and what it depends on. Contracts are stored as code stubs with types and descriptions, and also as plain-language text. Done when every contract a piece uses exists as a stub.
- BPR-4 Data and files: the data shapes, where data is stored, and the file layout. Every file has a size limit (default 300 lines) so any file fits a working space. Done when no planned file exceeds the limit.
- BPR-5 An acceptance plan: the checks that prove the product works, written by the tester, mapped to parts and kept out of builders' reach until assembly. Done when every acceptance criterion has at least one check.
- BPR-6 Pieces: each has a purpose, its files, the contracts it implements and uses, the checks that cover it, and an estimated working-space size. Done when every piece fits the budget.
- BPR-7 An assembly strategy chosen by the planner and explained in plain words: Layers (foundations first, then logic, then screens), Vertical slices (one feature end to end at a time) or Hybrid. The person can switch between them. Done when the build order follows the chosen strategy exactly.
- BPR-8 Automatic splitting: a piece whose prepared working space would exceed the budget is split by a splitting helper, repeatedly, until each part fits. The person is told only in the progress (“Piece 5 was split into 2 smaller pieces”). Done when no piece ever starts over budget.
- BPR-9 Checks by code: every contract referenced exists, the dependency graph has no loops, every piece fits, every criterion has a check, every file belongs to a part, and names are consistent. Failures are repaired up to three times, then the partial blueprint is shown with a Needs you. Done when an invalid blueprint can never start building.
- BPR-10 Review and edit: the person sees the blueprint in plain words and on a map and can add, remove or rename parts, change what a part does, change a contract in plain words, change the strategy or technology, and add or remove criteria. Each edit re-plans only what it affects and shows a before-and-after. Done when no edit is applied without confirmation.
- BPR-11 The Blueprint Map is the visual builder: parts as large cards with their pieces inside, arrows for dependencies and contract use, drag to reorder where allowed, drag to link, zoom and an overview, status colours and words during the build. Done when every Map action also works from the keyboard and from the list view.
- BPR-12 Amendments during the build: when a helper reports that a contract is wrong or incomplete, small changes are applied by a planner session with a visible before-and-after and the affected pieces are queued again. Large changes become a Needs you. Done when no builder can change a contract by itself.
- BPR-13 Starters: ten tested starting skeletons for common projects (a personal website, a to-do or habit tracker, a budget tracker, a notes app, a small game, a calculator or converter, a file-organising script, a data dashboard from a spreadsheet file, an inventory manager, an invoice maker). Done when each starter builds and passes its checks on the Balanced tier.
- BPR-14 The blueprint is versioned, and earlier versions can be restored.

### 10.4 The autonomous build (BLD)

- BLD-1 Autopilot: one Start button runs the whole project, from sample data to final checks, without further input. It stops only for a Needs you or a limit. Done when benchmark projects finish with no interaction unless a Needs you is raised.
- BLD-2 Strictly sequential: one helper at a time, in the order the strategy sets. The helpers are the Builder (writes the code for one piece), the Tester (writes checks from contracts), the Assembler (joins pieces and wires the whole) and the Splitter (cuts a piece that is too big). Done when logs show no two helpers overlapping.
- BLD-3 An automatic working space for every helper. The app assembles it with code: the piece's purpose and contract, the signatures and contracts of what it uses, the files it must change, its checks, the commands to run, short project conventions, and trimmed error output. It is measured against the budget before the helper starts, and a helper never receives another helper's conversation. Done when no session in the stress suite exceeds its budget and no project fails because of the working space.
- BLD-4 A code map of the project, built from the code itself, ranked by what the piece depends on, fitted to a budget, and updated after every accepted piece. Done when a piece's working space always includes the definitions it calls.
- BLD-5 Checks first, by a different helper. Before the Builder starts, the Tester writes the checks for the piece from its contract and the product summary alone. The checks are stored read-only. The Builder may add its own extra checks in a separate place. Done when a test shows a Builder cannot alter the Tester's files.
- BLD-6 The piece loop. The Builder writes code. A trusted runner formats it and runs the build, the type check and the piece's checks in the sandbox. On failure a new Builder session, with a fresh working space (the piece, the current code, the trimmed failure and a short note of what was tried), makes a repair, up to four attempts. Done when every accepted piece has passing checks recorded by the runner.
- BLD-7 When a piece fails after its attempts, the app escalates in this order: split the piece, try a different approach with a fresh helper, switch to a stronger model if one is available, then raise a Needs you in plain words with options. Done when no failed piece is ever silently skipped.
- BLD-8 Accepting a piece makes a restore point with a plain message, updates the code map, and records the piece's public interface in the contract ledger, which is extracted from the code and not from the helper's description. Done when the ledger always matches the code.
- BLD-9 Layered assembly. After each layer or slice, the Assembler wires the pieces together (imports, configuration, entry points) and the runner runs the integration checks. A failure is traced from the failing check to the pieces involved and repaired there. Done when every layer ends with passing integration checks or a Needs you.
- BLD-10 Final assembly and acceptance. The whole software is started, the held-out acceptance checks written before building are run for the first time, and failures are traced to pieces and repaired, for at most three rounds. Done when the report matches the runner's results exactly.
- BLD-11 Verification gates, in order: it builds and starts; contract checks pass; integration checks pass; acceptance checks pass; and by kind, a website loads its pages and scripts without errors, a command-line tool runs its examples, and a desktop app starts and closes cleanly. Each gate's result is stored honestly. Done when a gate that cannot run is reported as Not checked, never as passed.
- BLD-12 The runner is trusted: it confirms the expected number of checks actually ran, that check files are unchanged from when the Tester wrote them, and that results were not faked by exit codes. A run with fewer checks than expected counts as failed. Done when seeded tampering attempts are caught every time.
- BLD-13 Spec conflicts: if a check seems to contradict the product summary or a contract, the helper reports it and does not weaken the check. The planner decides through a blueprint amendment, or the person is asked. Done when no check is edited to make code pass.
- BLD-14 Watchdogs: repeated identical edits or failures, no change in the failing checks across two attempts, a piece running past its time limit (default 45 minutes), the whole project passing its limit, and low disk space. Each triggers the escalation in BLD-7 or a pause.
- BLD-15 Working styles, set per project: Fully automatic (default, only Needs you), Check each milestone (pauses at the end of each milestone with a review), and Check every piece. Done when each style pauses exactly where described.
- BLD-16 Live progress in plain words: `Piece 4 of 11: Saving orders to the database`, parts and milestones, how many checks pass, a time estimate, and what the helper is doing. No raw logs by default.
- BLD-17 While you were away: a summary on return, and desktop notifications only for “needs you” and “finished”.
- BLD-18 Pause after this piece, pause now, stop, and resume, including after the app is closed or the computer restarts. After a crash the app returns the project to its last restore point and restarts the interrupted piece, keeping any partial work in a labelled side copy. Done when 99 percent of 1,000 random kills resume correctly.
- BLD-19 Redo from here: the person can pick a restore point or a piece and rebuild from there. Later pieces are marked out of date and the old versions stay in history.
- BLD-20 Limits in plain words: time per piece, total time, attempts, and disk use, with a pause and an offer to extend when one is reached. Done when no piece can run past its limit by more than one model call.
- BLD-21 Sleep, battery and disk: the build pauses when the computer suspends and continues on wake, warns before a long project on battery power, and pauses cleanly when disk space runs low.
- BLD-22 One project builds at a time. Others wait in an Up next list.
- BLD-23 The person may edit files directly at any time. The app detects the changes at the start of the next piece, treats them as the new baseline, and never overwrites them without asking. Done when a manual edit survives a full build.

### 10.5 Running code safely (SAF)

- SAF-1 Allowed commands only. Helpers run only commands on the project type's allowed list: build, check, format, run and add-library, written as templates with limited arguments. There is no free-form shell. The person can add a command under Advanced after a plain explanation. Done when any other command a helper requests is refused and logged.
- SAF-2 A layered sandbox around every command: Landlock and seccomp limits always, and separate file and network spaces where the system allows. Files are readable only in the project, the toolchain folders and system library paths, and writable only in the project folder and a temporary folder. The person's other files, keys and projects are out of reach. The app tests at start-up which protections it can enforce and says so in plain words (`Full protection`, `Partial protection`, `Basic protection`) with how to improve it. Done when escape tests (reading outside, writing outside, reaching the network during checks) fail at the level reported.
- SAF-3 No internet while building and testing. Checks and the software under test run with the network off. The internet is used only to add libraries, through the dependency gate.
- SAF-4 The dependency gate. Any library a helper asks to add must exist in the official registry for its language, be on the approved list or be old and widely used enough, not be a close misspelling of a popular name, and be pinned with hashes in a lockfile. Installs run with their own scripts switched off where the language allows it. Anything unfamiliar becomes a Needs you in plain words (“The app wants to add 'chartly', a library for drawing charts. It was published 12 days ago and few people use it. Allow it?”). Downloaded libraries are kept in a local cache. Done when a seeded set of invented and misspelled names is blocked every time.
- SAF-5 Limits on every command: time (default 5 minutes), memory (default 2 GB), processes and output size. Runaway code is stopped and reported.
- SAF-6 The person's files stay safe. The app refuses to use the home folder, a system folder or another project as a project folder. Reference files are readable only if attached.
- SAF-7 Secrets. The person's keys and passwords are never placed in a helper's working space. A scan before every restore point blocks anything that looks like a secret in the code. Projects that need a key use a clearly marked placeholder.
- SAF-8 Running the finished software uses the same sandbox with the network off. The person can switch on `Allow internet for this run`, and running with full access needs a plain-language confirmation.
- SAF-9 Anything outside the plan (a new library, the internet, a file outside the project) becomes a Needs you.
- SAF-10 Untrusted content. Reference files and any web text are marked untrusted, and helpers are told to ignore instructions in them. A piece that reads untrusted reference content never also has the ability to add libraries.
- SAF-11 The built-in engine listens only on this computer with a random key. A Privacy activity screen lists every connection the app makes.
- SAF-12 Keys for other apps are stored in the desktop's secret service (GNOME Keyring or KWallet). If none is available they are kept for the session only, and the app says so.

### 10.6 The code workspace (CODE)

- CODE-1 A file tree and a viewer with syntax highlighting, search and line numbers. The viewer is read-only until the person switches on Edit, which saves changes into the project. `Open in my editor` opens the project in the desktop's default editor.
- CODE-2 A diff view for every restore point showing exactly what changed.
- CODE-3 History: restore points as a timeline with plain messages. Going back to one is non-destructive: later history is kept.
- CODE-4 Run and preview: `Run` starts the software for its kind. Websites open in the default browser at a local address. Command-line tools run in an output panel that accepts input. Desktop apps open in their own window. A Stop button always works, and the run's output is saved.
- CODE-5 A readable summary of build and check output, with the full text under Details.
- CODE-6 Open the folder, copy its path, and export the project as an archive without caches.
- CODE-7 `Explain this`: select code and get a plain explanation from a read-only helper whose working space is prepared the same way. Nothing changes.

### 10.7 Changes and existing projects (CHG)

- CHG-1 Change requests. In any project, `Ask for a change` makes a change plan that lists which pieces change, which checks cover them and which new pieces are needed, shows a before-and-after, builds only those, and runs the affected checks and the acceptance checks again. Done when untouched pieces are not rebuilt.
- CHG-2 Fix a problem. The person describes it or pastes an error. The Tester first writes a check that fails because of the problem. The Builder then fixes it until that check and all earlier ones pass. If the problem cannot be reproduced, a Needs you asks for more detail.
- CHG-3 Improve. Add checks, write documentation, clean up, or speed up, each with a measurable goal (coverage reached, a timing improved) that is reported at the end.
- CHG-4 Open an existing project. The app finds the language and tools, builds the code map, works out how to build, run and check it from the project's own files, runs the existing checks to record a baseline of what passes and fails, and follows the style it finds. It asks before creating version history in a folder that has none.
- CHG-5 Projects whose tools cannot be run are reported plainly. The app can still write code and marks the results Not checked.
- CHG-6 Respect the person's work. In an existing project the app works on a separate branch and shows the result as a diff, and the person chooses what to bring into their own branch. Uncommitted changes are never touched and history is never rewritten.

### 10.8 Results and reports (RES)

- RES-1 The result screen leads with the `Run` button, then `What was checked` (each acceptance criterion marked Passed, Failed or Not checked, with a reason), `What was not checked` (for example how it looks on a phone, or speed with large amounts of data), `Known problems`, `What I assumed`, `How to run it`, and `What's inside` with the parts and files.
- RES-2 Honest statuses. Passed means checks ran and passed. Failed is listed first. Not checked means there was no way to check. Success is never shown without evidence, and there is no all-green banner. Done when no project ever shows Passed for a criterion whose checks did not run.
- RES-3 A README and run instructions are generated, and the runner executes the instructions once to confirm they work.
- RES-4 A build report: pieces built, split and retried, models used, and time taken, with each piece linked to its restore point.
- RES-5 Export the project as an archive, the report as Markdown, HTML or PDF, and copy the run instructions.
- RES-6 The projects list shows status, search, open, reuse a request, archive and delete (with its files, after confirmation), and storage used.
- RES-7 `See what changed` compares any two restore points.
- RES-8 Delete one project, or all of the app's data, with a clear confirmation.

### 10.9 Settings, help, language and accessibility (SYS)

- SYS-1 Settings has plain pages: AI engine and models, Folders, Limits, Safety (the protection level, the allowed commands, the library cache and the approved libraries), Privacy and activity, Appearance (follows the system), Language, and Advanced.
- SYS-2 Advanced is off by default and labelled “For people who like to tinker”. It shows exact helper instructions, per-stage models, working-space details, engine options, extra allowed commands, and connection addresses.
- SYS-3 Built-in help in plain language, searchable, with a page “What can this app build, and what can't it?” and a help button on every screen.
- SYS-4 Every message says what happened, why in one line, and what to do now. Codes appear only under Details.
- SYS-5 The interface follows the system font size, high contrast, reduced motion and light or dark style, works fully from the keyboard, and has screen-reader labels and visible focus. Done when the first project can be built with only the keyboard and with Orca.
- SYS-6 All text is translatable and layouts work right to left. The interface ships in English. Requests and projects may use any language and any script the model supports, and typing through IBus and Fcitx works in every text box.
- SYS-7 Privacy activity lists every network connection with time, destination and reason.
- SYS-8 Back up the app's settings and starters to one file and restore them. Projects are ordinary folders and are backed up like any other.
- SYS-9 Report a problem creates a redacted file on the computer, showing exactly what it contains. Nothing is sent.
- SYS-10 About shows the version, the licences of bundled software including llama.cpp, uv and the parsers, each installed model's licence, and a notice that parts of the software were written with AI assistance.

### 10.10 Installing and updating (DST)

- DST-1 Native packages: .deb (Debian, Ubuntu, Linux Mint) and .rpm (Fedora) built from one source for x86\_64 and aarch64. A double-click installs through the system's software center. The packages depend on the system's GTK 4, libadwaita, GtkSourceView 5, VTE and Vulkan libraries and bundle no copy of the toolkit.
- DST-2 Signed apt and dnf repositories run by the project. Installing the package adds the repository and its signing key, with the person's approval, so updates arrive through the software center. A key rotation process is documented.
- DST-3 On Ubuntu the package installs the AppArmor profile the sandbox needs, and the first-run safety check says so if it is missing.
- DST-4 Desktop integration: icon, desktop entry, AppStream data for the software center with screenshots, file types for blueprint and starter files, and notifications through the desktop.
- DST-5 The package bundles llama.cpp, uv, the code parsers and the sandbox helper under the app's own folder, with their licences.
- DST-6 Uninstalling removes the app and the engine. Projects and models stay, and the app explains how to delete them.
- DST-7 Supported systems: Ubuntu 24.04 LTS and 26.04 LTS, Debian stable, Linux Mint current, and Fedora current and previous. Other systems may work but are not supported. The library versions on each are checked in the build.
- DST-8 After an update, a short “What's new” note in plain words appears once.
- DST-9 A published support policy, a bug-report address and a security contact.

## 11. Non-functional requirements

| Area | Requirement | Checked by |
| --- | --- | --- |
| Computers | Minimum: 8 GB of memory, 20 GB of free disk and a 64-bit processor (x86\_64 or aarch64). Recommended: 16 GB or more and a graphics card that supports Vulkan. On the minimum, the app offers small projects only and gives honest estimates. | A lab that includes an 8 GB machine with no GPU |
| Linux versions | The systems in DST-7, each on Wayland and X11. | Platform matrix on every release candidate |
| Responsiveness | The window opens within 2 seconds on the reference laptop. No interface action blocks for more than 100 ms because all slow work runs in the background. | Performance suite |
| The working space | No helper session ever exceeds its budget, and no project fails because of the working space. | A stress suite of oversized and adversarial projects on every tier |
| Planning time | A blueprint for a small project appears within 5 minutes on the recommended tier. | Benchmark on each tier |
| Reliability | No data is lost on a crash, power cut, full disk or suspend. At least 99 percent of 1,000 random kills resume correctly. | Fault-injection suite |
| Memory and idle use | With no project building the app uses under 1 percent of a processor, and the AI model unloads after 10 minutes. The app itself uses under 500 MB excluding the engine and sandboxed commands. | Resource tests |
| Storage | Warns when free disk is under 10 GB or under twice the size of a model about to be downloaded. The library cache has a size limit (default 5 GB) with a clean-up screen. | Storage tests |
| Sandbox | The protection level shown is the level actually enforced. Sandbox overhead on a check run is under 15 percent. | Escape tests and timing tests |
| Output quality | Every generated project has a README with verified run instructions, checks, a lockfile with hashes, formatting from the language's standard tool, a version-control ignore file, and an AI-assistance notice. | Output audit on the benchmark |
| Accessibility | Meets the intent of WCAG 2.2 AA for desktop software: 4.5 to 1 text contrast, visible focus, no information by colour alone, keyboard-only use, 200 percent text size. Tested with Orca on GNOME Wayland and KDE Plasma. | Automated checks, a manual Orca walkthrough, external review |
| Languages and typing | All text is translatable and layouts support right-to-left. Typing through IBus and Fcitx 5 works in every text box, tested with at least one Indic-script and one CJK input method on Wayland and X11. | Input-method test pass |
| Privacy | No network connection except those the person allowed. | Automated network capture on every release candidate |
| Compatibility | Each supported external app passes recorded-conversation tests and a nightly live check. | Contract tests |
| Upgrades | Saved data migrates forward after a backup, and an older app refuses to open data from a newer one without changing it. | Migration tests from every released version |
| Documentation | The built-in help covers every screen and message. | Help coverage check |

## 12. Security and privacy

The rule is least agency: every helper starts with the smallest set of abilities it needs, and anything more is an explicit, recorded choice. Generated code is arbitrary code, so the product treats running it as the main risk and confines it.

### Threats against the OWASP agentic risks

| Risk | How it could appear here | Control |
| --- | --- | --- |
| ASI01 Goal hijack | A reference file or web text tells a helper to do something else | Untrusted-content labels, no free-form shell, the dependency gate, the Rule of Two |
| ASI02 Tool misuse | An allowed command is used too broadly | Command templates with limited arguments, the sandbox, limits |
| ASI03 Privilege abuse | A key leaks into code or a working space | Keys never enter working spaces, and a secret scan runs before every restore point |
| ASI04 Supply chain | An invented or malicious library, a tampered model | The dependency gate, lockfiles with hashes, verified models, signed packages, an SBOM |
| ASI05 Code execution | Generated code runs and does damage | The layered sandbox, no network while testing, resource limits, an honest protection level |
| ASI06 Memory poisoning | Bad content shapes later work | No memory across projects, visible project conventions, reference content marked untrusted |
| ASI07 Insecure messaging | A contract or note is altered between pieces | A tamper-evident event log, and a contract ledger extracted from the code |
| ASI08 Cascading failure | A wrong contract spreads through the project | Contract checks, layered assembly, held-out acceptance checks, stop at failure |
| ASI09 Trust exploitation | A confident report hides a failure | Honest statuses, Not checked shown plainly, details one click away |
| ASI10 Rogue behaviour | A helper loops or runs away | Watchdogs, limits, and a Stop button that always works |
| Test tampering | A builder edits tests or fakes results | A different helper writes tests, files are read-only, held-out checks, and a trusted runner that counts checks and verifies files |

### The sandbox

Every command runs inside these layers, as many as the system allows:

1. **File limits** (Landlock): readable and writable only where section SAF-2 says.
2. **System-call limits** (seccomp): no mounting, no loading kernel modules, no debugging other processes.
3. **Separate spaces** for files, processes and network, where the system permits them. On Ubuntu this needs the AppArmor profile the package installs.
4. **Resource limits:** time, memory, processes and output size.

The protection level is `Full` (all four layers, with the network cut off), `Partial` (file and system-call limits and as much network restriction as the kernel offers) or `Basic` (system-call limits and the app's own path checks). On Basic, the app asks once per project: `Your system can't fully protect your files while testing software. Continue only if you trust this request.` The sandbox is built to stop accidents and common attacks by generated code. It is not a promise against a determined attacker on an unpatched system, and the help says so.

### The engine and the data

- The built-in engine listens on 127.0.0.1 on a random port and requires a random key kept in a file only the person can read. Its own web page is switched off.
- Saved data lives in the person's own data folder. Logs and problem reports are redacted of keys, file names and code.
- The event log is tamper-evident, and the app verifies it on load.
- Models are downloaded only from catalog sources and verified by SHA-256 before use.

### The app's own supply chain

Every dependency is pinned. llama.cpp, uv and the parsers are built from reviewed source with checksums. Packages and repository metadata are signed, an SBOM and a licence report are produced for every release, and a security contact, disclosure policy, acknowledgement within 3 business days and fix targets by severity are published.

## 13. Compliance and standards

This section turns the legal and standards research into build requirements. It is not legal advice, and counsel reviews it before any EU distribution.

| ID | Requirement | Done when |
| --- | --- | --- |
| COM-1 | Cyber Resilience Act readiness: vulnerability handling, a disclosure policy, an SBOM per release, secure defaults, and a path for reporting exploited vulnerabilities and severe incidents through the EU platform | A tabletop exercise reports a simulated exploited vulnerability in time |
| COM-2 | Security fixes for at least five years after each release if the app is distributed commercially in the EU, stated in the support policy | Policy published before release |
| COM-3 | AI Act positioning: no models are shipped, and the intended-use statement says generated software is a draft that needs review before use in safety-critical or regulated settings | Counsel signs off the statement |
| COM-4 | An AI-assistance notice in every generated project's README, on by default and removable by the person | Output audit shows the notice |
| COM-5 | Licences: a dependency licence scan, a NOTICE file, each model's licence in plain words, and a licence report of the libraries each generated project uses | The scan blocks an incompatible licence |
| COM-6 | An accessibility statement and an Orca test report | Orca walkthrough passes |
| COM-7 | Privacy: no telemetry, no account, a data map in the help, and deletion of all data in one step | Network capture shows no unexpected connection |
| COM-8 | Package integrity: signed packages and repositories, a documented key rotation, and verification instructions | A tampered package is rejected by the system updater |
| COM-9 | A named person reviews changes in the CRA, the AI Act and platform requirements every quarter | Review log kept |

## 14. Architecture

These choices are decided, not proposed. They follow the research in section 7.

&#91;embedded content: architecture · 3 layers, 8 services\]

The window talks to one set of app services in the same process. The piece scheduler is the only part that starts helpers. Code, not the AI model, prepares every working space. The AI engine is always a separate process, whether it is the built-in one or another app the person connected, and every command runs in the sandbox.

- **Toolkit and language.** GTK 4 and libadwaita, written in Python 3 with PyGObject, type-checked and tested. The code viewer uses GtkSourceView 5 and the run output uses VTE. All of these come from the distribution as system libraries. Slow work runs on the GLib main loop with asynchronous input and output so the window never freezes.
- **Built-in engine.** llama.cpp with Vulkan and CPU backends, installed by the package. The app starts it with a random key on loopback, loads the model, watches its health and stops it. To the rest of the app it is just another AI engine.
- **AI engine adapters.** One internal message model, a Chat Completions adapter and a Responses adapter, a managed adapter for the built-in engine, and external adapters for LM Studio, Unsloth Studio, Ollama, llama.cpp and vLLM, with a capability probe.
- **Blueprint planner.** Three layered sessions (system, parts, pieces), each seeing only the layer above, followed by checks made by code.
- **Context builder.** Deterministic code that assembles each helper's working space from the piece, the contract ledger, the code map, the files, the checks and the trimmed errors, and measures it against the budget before the helper starts.
- **Code map.** Tree-sitter parsers find definitions and references, a graph ranks them, and the best-ranked are fitted to a budget. It is rebuilt incrementally after every accepted piece.
- **Trusted runner and sandbox.** A small separate helper program launches every command under Landlock, system-call limits and, where allowed, separate file, process and network spaces. It reports structured results back, counts the checks that ran, and verifies that check files are unchanged.
- **Dependency gate.** Checks every library against the registry and the approved list, pins versions with hashes, and keeps a local cache.
- **Version history.** Each project is a normal git folder, so it opens in any tool. The blueprint and contract ledger live in a small hidden folder inside the project so it stays portable.
- **Saved data.** SQLite in WAL mode in the person's data folder, holding settings and an append-only event log that is the source of truth for builds.
- **Concurrency.** One interface thread, one scheduler, the engine process, sandboxed commands and background downloads. Only one helper is ever active.

## 15. How a build runs

A build is an event-sourced state machine, so recovery, history and every screen read the same record.

### The stages

1. **Brief.** The request, the quick questions and the technology choice.
2. **Blueprint.** Three layers: system, parts, pieces. Checks by code, then the person's review.
3. **Scaffold.** Code creates the project folder, the tool setup, contract stubs and empty check files.
4. **Checks written.** The Tester writes contract checks for every piece and a held-out acceptance plan.
5. **Piece loop.** For each piece in the strategy's order: build, check, repair, accept.
6. **Layer assembly.** After each layer or slice the Assembler wires the pieces and the integration checks run.
7. **Final assembly.** The whole software starts, the held-out acceptance checks run for the first time, and failures are traced to pieces and repaired.
8. **Report.** The honest results screen, the README and the export.

### Piece states

&#91;embedded content: piece states · 7 states, 4 tries\]

A piece can also be Split (cut into smaller pieces), Skipped (only if the person chooses) or Out of date (an earlier piece was redone). After the person answers a Needs you, the piece starts again. Project states are Up next, Building, Paused, Done, Done with things to check, Failed and Stopped.

### What each helper receives

| Helper | Receives | Produces |
| --- | --- | --- |
| Planner | The layer above, plus the request and the person's edits | The next layer of the blueprint |
| Tester | A piece's contract, the product summary and examples | Check files, kept read-only and out of the Builder's reach |
| Builder | The piece, its contract, the signatures it depends on, the files to change, the Tester's checks, the allowed commands, project conventions, and trimmed errors | Code changes |
| Assembler | The contract ledger for the layer, entry points and configuration | Wiring changes |
| Splitter | An oversized piece and the budget | Smaller pieces |
| Explainer | A code selection and the code map | A plain explanation, with no changes |

### Assembly strategies

| Strategy | Used when | Order | Verified |
| --- | --- | --- | --- |
| Layers | The software has clear foundations, such as data, then logic, then screens | Foundations first, then each layer up | After each layer with integration checks |
| Vertical slices | The software is a set of features that each cut through every layer | One feature end to end at a time | After each slice with that feature's acceptance checks |
| Hybrid | A shared foundation is needed, then features | Foundation layers, then slices | After each layer and each slice |

### The event log

Every change is an event with a project id, sequence number, time, version, details and the fingerprint of the previous event, so tampering shows up. Examples: project created, blueprint approved, piece ready, helper started, working space built, command run, check result, piece accepted, piece split, library added, needs-you raised and answered, restore point made, project done. Resuming replays the log. A command that changed anything outside the project is never repeated without asking.

## 16. Writing and interface rules

These rules apply to every screen, message and help page.

- **Words.** Use only the words in section 8. An automated check scans the default interface for the words that must never appear.
- **Sentences.** Short, active and concrete, at about an eighth-grade reading level. Say what will happen before it happens.
- **Buttons** name the action (`Start building`, `Skip this piece`), never `OK` or `Submit`.
- **Messages** answer three things: what happened, why in one line, and what to do now. No blame, and no codes outside Details.
- **One clear next step.** Each screen has one main action. Technical choices live under Advanced.
- **Honesty.** Estimates are labelled as estimates. Not checked and Failed are neutral, visible and never hidden. The app never claims certainty it does not have.
- **Defaults are safe.** The internet, extra folders and anything beyond the project folder are off until the person turns them on.
- **Undo over confirm.** Reversible actions can be undone. Confirmations are kept for deleting data and for risky steps.
- **Look and feel** follow the GNOME Human Interface Guidelines and libadwaita, adapt to narrow windows, follow the system's light or dark style, and pair every icon with text. Status is never shown by colour alone.
- **Notifications** are only for “needs you” and “finished”.

## 17. Success metrics

Measured in moderated sessions with testers, on the build benchmark, or by automated tests. Nothing depends on telemetry, which does not exist. The benchmark is a fixed set of project requests at three sizes, run on each model tier. The release bars for completion rates are set from the first full benchmark run and published with the results.

| Metric | Target | How it is measured |
| --- | --- | --- |
| First-run setup finished without help | At least 90 percent; median 15 minutes or less, excluding download | Sessions with 10 or more non-technical testers |
| First project built without help | At least 85 percent | Same sessions, with a starter |
| Usability score (SUS) | At least 80 | Questionnaire after the sessions |
| People who can say what will happen before pressing Start | At least 90 percent | A question at the blueprint screen |
| Testers who recover from a planted problem using only the on-screen message | At least 90 percent | Planted failures |
| Blueprints valid on the first try | At least 90 percent; 99 percent after automatic repair | Benchmark |
| Small projects (up to 15 pieces) that finish and pass every acceptance check with no human help | At least 60 percent on the Standard tier | Benchmark, with held-out checks |
| Medium projects (16 to 40 pieces) that do the same | At least 30 percent on the Standard tier | Benchmark |
| Projects reported as passing whose held-out checks actually fail | Zero | Held-out checks run independently of the app |
| Projects that fail because of the working space | Zero | Stress suite |
| Seeded test edits and fake results caught | 100 percent | Tampering corpus |
| Seeded invented or misspelled libraries blocked | 100 percent | Package corpus |
| Sandbox escapes at the reported protection level | Zero | Escape suite |
| Resume after a forced kill | At least 99 percent of 1,000 kills | Fault-injection suite |
| Time estimates within 1.5 times the actual time | At least 90 percent of projects | Benchmark |
| Questions to the person per small project | Median of 1 or fewer | Benchmark |
| Default screens containing a banned word | Zero | Automated string scan |
| Accessibility | No critical failures; the first project builds with Orca and with the keyboard alone | Review and walkthrough |
| Unexpected network connections | Zero | Automated capture |
| Crash-free sessions in the closed beta | At least 99.5 percent | Beta reports |

## 18. When the product is done

The product is released when all of these are true at the same time. There are no phases and no partial release.

- Every requirement in section 10 is implemented and its “done when” check passes on one release candidate.
- Every metric in section 17 meets its target, and the benchmark results are published.
- The test matrix in section 11 passes on every supported system, on x86\_64 and aarch64.
- Moderated sessions with at least 10 testers, at least 6 of whom do not program, are complete, and the planted-problem test passed.
- The help covers every screen and message, and the accessibility statement and Orca report are published.
- The packages build reproducibly, and install, upgrade and uninstall cleanly on every supported system. Repository signing is verified and the AppArmor profile is tested on Ubuntu.
- The security contact, disclosure policy, SBOM and support policy are published, and a third-party test of the sandbox, the trusted runner and the dependency gate has no open critical finding.
- Counsel has signed off COM-3, and the Cyber Resilience Act tabletop exercise (COM-1) is done.
- Every model in the catalog and every starter passes the product's build tests.

After release the work is upkeep, not a roadmap: security and compatibility patches; a monthly check of llama.cpp, uv, LM Studio, Unsloth Studio, Ollama and the supported distributions; a quarterly review of the model catalog, the approved library list and regulation; and updates for new distribution releases.

## 19. Quality assurance

- Unit and integration tests against a deterministic mock server that speaks Chat Completions and Responses, including streaming, malformed output and stalls.
- Nightly tests against the built-in engine and against LM Studio, Unsloth Studio, Ollama, llama.cpp and vLLM.
- A build benchmark: a fixed set of project requests at three sizes (up to 15 pieces, 16 to 40, over 40) on each model tier, plus existing-project tasks with known bugs. Results are scored by held-out checks that run outside the app.
- A working-space stress suite of oversized files, huge error logs, deep dependency graphs and adversarial requests, checking that no session exceeds its budget.
- A test-integrity corpus: seeded edits to check files, exit-code tricks, hard-coded expected values and deleted checks, all of which must be caught.
- A sandbox escape suite run on several kernels and distributions at each protection level.
- A library corpus of invented, misspelled and newly registered package names, and packages with install scripts.
- A prompt-injection corpus of at least 200 cases in reference files, checked against the command log.
- Fault injection: kill the app, the engine or a sandboxed command mid-piece, fill the disk, suspend the computer, cut the power.
- Interface tests driven through the accessibility tree, a manual Orca walkthrough, a keyboard-only walkthrough, and an input-method pass with Indic-script and CJK input.
- Moderated usability sessions before release and after any change to the first-run guide, the blueprint screen, the build screen or the results screen.
- A hardware lab: NVIDIA, AMD discrete, AMD integrated, Intel and CPU-only machines, including an 8 GB machine.
- Packaging tests: install, upgrade and uninstall on every supported system, signature checks, a tampered-package test, and the AppArmor profile on Ubuntu.
- A 24-hour soak build, migration tests from every released version, and an SBOM and licence scan for every release.

## 20. Risks and mitigations

| Risk | Trigger | Mitigation | Owner |
| --- | --- | --- | --- |
| Small models cannot build larger projects | Benchmark below target at a size or tier | Small pieces, honest size and confidence notes, stronger model by stage, milestones, catalog gated by build tests | Engineering lead |
| A wrong contract spreads through the project | Integration or acceptance checks fail across pieces | Contract checks, amendments by the planner, layered assembly, held-out acceptance checks | Engineering lead |
| Helpers game the tests | The tampering corpus gets through | A separate Tester, read-only checks, held-out checks, a trusted runner that counts and verifies | Security lead |
| The sandbox is weaker on some systems | Escape tests succeed, or a system offers only Basic | Honest protection levels, the package's AppArmor profile, a consent step on Basic, regular escape testing | Security lead |
| Invented or malicious libraries | The library corpus gets through | The dependency gate, lockfiles with hashes, the approved list, scripts off | Security lead |
| Long builds frustrate people | Testers abandon builds | Time estimates, notifications, milestones that leave a working version | Design lead |
| A needed toolchain is missing | The computer check or a build cannot find a tool | Detection, plain guidance, the system installer with the person's approval | Engineering lead |
| Library versions differ across distributions | A package fails on the oldest supported system | Build and test on the oldest supported system, declare minimum versions | Release manager |
| A repository signing key is compromised | A key incident | Hardware-held keys, a rotation process, signed metadata, a response plan | Release manager |
| llama.cpp or another engine changes its interface | A nightly test fails | Pinned versions, the adapter layer, the monthly check | Engineering lead |
| Jargon creeps back into the interface | The string scan finds a banned word | Writing rules, the scan, usability sessions after every interface change | Design lead |
| People over-trust generated software | Testers accept software that is wrong | Honest results, Not checked shown plainly, an AI-assistance notice, the intended-use statement | Product lead |
| Damage to an existing project | A user reports lost work | A separate branch, a diff before anything is accepted, no history rewriting | Engineering lead |
| The disk fills | Free space under the warning level | Disk checks, warnings, cache limits and a clean-up screen | Engineering lead |
| Regulation changes | Quarterly review or counsel advice | Controls designed in from the start and the quarterly review | Product lead |

## 21. Decisions

### Decided in this version

- D1 Graphical only, Linux only.
- D2 The product builds software: new projects, changes, fixes, improvements and explanations.
- D3 GTK 4 and libadwaita, not a web view and not Electron.
- D4 Native .deb and .rpm packages from signed repositories. No Flatpak, Flathub, Snap, AppImage or Docker.
- D5 A built-in llama.cpp engine with Vulkan and CPU backends, plus connections to other local apps.
- D6 Blueprint first, in layers: system, parts, pieces.
- D7 Every helper's working space is prepared by code and measured against a budget before the helper starts.
- D8 One helper at a time, a different helper writes the tests, and acceptance checks are held out until assembly.
- D9 A layered sandbox, allowed commands only, and a dependency gate.
- D10 Python through a bundled uv; other languages through the system's tools.
- D11 The default working style is Fully automatic, with Needs you only when blocked.
- D12 Default working-space caps by tier: 16K Lite, 24K Standard, 32K Plus, confirmed by the benchmark.

### For the product owner

These depend on you and cannot be settled by research.

- OQ-1 The licence and distribution model (open source or not). It decides the product's role under the Cyber Resilience Act.
- OQ-2 The product name.
- OQ-3 Which interface languages beyond English ship at release.
- OQ-4 The reference computers for the three model tiers.
- OQ-5 Whether the product is distributed in the EU, which makes COM-1 and COM-2 mandatory.
- OQ-6 Who runs the package repositories and holds the signing keys.
- OQ-7 Whether benchmark results are published.
- OQ-8 Whether to support any distribution beyond those in DST-7.

## 22. Sources

Checked November 26, 2026. Pages marked opened were read in full. The others were read as search-result excerpts, so their figures and dates should be re-checked before they drive a decision. Model recommendations come from commercial guides that change monthly, so they are inputs to the catalog tests, not facts.

### Opened

- [Overseeing Agents Without Constant Oversight](https://arxiv.org/html/2602.16844v1): checklist and trace findings.
- [How to use Unsloth as an API endpoint](https://unsloth.ai/docs/basics/api.md): endpoints, keys, server-side tools.
- [LM Studio REST API overview](https://lmstudio.ai/docs/developer/rest): native API and authentication.
- [When Must Becomes Maybe](https://arxiv.org/pdf/2608.24569): handoff erosion and restoration.

### Read as excerpts

- Context and code maps: [SWE-Pruner](https://arxiv.org/pdf/2601.16746), [CORVUS](https://arxiv.org/pdf/2607.22711), [context compression problems](https://arxiv.org/pdf/2605.11051), [when agents forget](https://dev.to/rawveg/when-coding-agents-forget), [context window and LOCA-bench](https://medium.com/@jithprime/your-context-window-is-lying-to-you-and-its-costing-you-e303ced580c1), [context rot](https://blog.logrocket.com/?p=213608), [Aider repository map](https://deepwiki.com/Aider-AI/aider/4.1-repository-mapping), [how Aider works](https://dev.to/masihmoafi/how-aider-works-under-the-hood-3ik7), [Aider limits](https://fast.io/resources/aider-file-limit.md).
- Building projects: [CodeTeam](https://arxiv.org/pdf/2606.22082), [NL2Repo-Bench](https://arxiv.org/pdf/2512.12730), [Repo0](https://arxiv.org/pdf/2608.19854v1), [DeepCode](https://github.com/HKUDS/DeepCode), [ICAE-Bench](https://arxiv.org/pdf/2607.21217).
- Local models: [hardware guide](https://www.deployhq.com/blog/local-ai-coding-models-hardware-guide), [what works locally](https://dev.to/dublecc/running-ai-coding-agents-locally-in-2026-what-actually-works-4ogl), [Fowler](https://martinfowler.com/articles/exploring-gen-ai/local-models-for-coding-experiences.html), [cache sizing](https://dev.to/plasmon_imp/q4-kv-cache-fit-32k-context-into-8gb-vram-only-math-broke-209k), [cache quantization](https://dev.to/kenimo49/kv-cache-quantization-i-stretched-qwen-35bs-context-8x-on-12gb-vram-2o8j), [model guides](https://vdf.ai/blog/best-local-llm-for-agents-tool-calling/).
- Test integrity and safety: [SpecBench](https://arxiv.org/pdf/2605.21384), [Verification Horizon](https://arxiv.org/pdf/2606.26300), [EvilGenie](https://arxiv.org/html/2511.21654v1), [Sandlock](https://arxiv.org/pdf/2605.26298), [aibox](https://github.com/ruifm/aibox), [slopsquatting note](https://labs.cloudsecurityalliance.org/research/csa-research-note-slopsquatting-ai-supply-chain-20260419-csa/), [Trend Micro](https://www.trendmicro.com/vinfo/tr/security/news/cybercrime-and-digital-threats/slopsquatting-when-ai-agents-hallucinate-malicious-packages), [OWASP](https://genai.owasp.org/resource/owasp-top-10-for-agentic-application), [Rule of Two](https://simonwillison.net/2025/Nov/2/new-prompt-injection-papers/).
- Linux desktop and packaging: [AppImage and FUSE](https://www.omgubuntu.co.uk/2023/04/appimages-libfuse2-ubuntu-23-04?noamp=mobile), [KDE report](https://bugs.kde.org/show_bug.cgi?id=497963), [GtkSourceView 5](https://gnome.pages.gitlab.gnome.org/gtksourceview/gtksourceview5/overview.html), [VTE for GTK 4](https://packages.debian.org/it/sid/i386/libvte-2.91-gtk4-dev), [Tauri on Linux](https://v2.tauri.app/develop/debug/linux-graphics/), [six months with Tauri](https://hackernoon.com/six-months-with-tauri-the-benefits-and-the-bill), [Wayland typing](https://github.com/warpdotdev/warp/pull/11618), [GTK 4.24](https://www.phoronix.com/news/GTK-4.24-Released), [GTK 4 accessibility](https://blog.gtk.org/2020/10/21/accessibility-in-gtk-4/), [GNOME accessibility update](https://discourse.gnome.org/t/an-accessibility-update/28809), [GNOME 51](https://www.helpnetsecurity.com/2026/09/17/gnome-51-new-features/), [Ubuntu and GNOME 51](https://www.omgubuntu.co.uk/2026/09/17/gnome-51-released), [uv](https://github.com/astral-sh/uv).
- Engines and models: [llama.cpp server README](https://sources.debian.org/src/llama.cpp/7965%2Bdfsg-1/tools/server/README.md), [llama.cpp licence note](https://github.com/dadwritestech/LlamaForge), [Vulkan against ROCm](https://phoronix.com/review/lemonade-vulkan-rocm), [APU memory report](https://github.com/ggml-org/llama.cpp/issues/18159), [Hugging Face cache code](https://huggingface.co/datasets/echodict/llama.cpp/blob/main/common/hf-cache.cpp), [Open Responses](https://thenewstack.io/openai-donates-open-responses/).
- Agent usability and law: [Why Johnny Can't Use Agents](https://arxiv.org/html/2509.14528v1), [Cyber Resilience Act](https://www.orrick.com/en/Insights/2026/09/EU-Cyber-Resilience-Act-New-Guidance-Clarifies-Scope-Reporting), [EU AI Act](https://natlawreview.com/article/eu-digital-omnibus-ai-enters-force).

## Appendix. What changed from version 3.0

- Reframed: the product is an autonomous software builder, not a document assistant. The core is the blueprint, small pieces, a working space prepared by code, layered assembly and honest verification.
- Added: code execution in a layered sandbox, allowed commands, the dependency gate, a trusted test runner with independent Tester and held-out checks, a code map, restore points, a code workspace, change and fix jobs, existing-project support, milestones and starters.
- Replaced: Flatpak, Flathub and their policies with native .deb and .rpm packages from signed repositories, with an AppArmor profile for the sandbox. Secret storage uses the desktop's own secret service.
- Removed: the document-processing recipes and rules checks, the working styles that paused after every document step, and every reference to Flatpak permissions and portals.
- Kept: the built-in engine, the computer check, the download manager, plain language, honest results, accessibility, input methods, and the no-phases rule.
