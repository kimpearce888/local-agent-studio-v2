"""The Help topics (SYS-3, spec 7.1, S21).

Seventeen topics in plain words, matched to the screens. Every topic has
a title and short paragraphs; the search finds a topic when the words
appear in its title or its body. Every message code is explained by the
topic that covers it.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Topic:
    id: str
    title: str
    body: list = field(default_factory=list)  # paragraphs in plain words
    codes: list = field(default_factory=list)  # message codes explained here


TOPICS: list = [
    Topic(
        "what-it-builds", "What can this app build, and what can't it?",
        [
            "This app builds small, useful software on your computer: "
            "command-line tools, small apps with a window, pages and "
            "dashboards that run on your machine, and scripts that tidy "
            "or move files.",
            "It builds one project at a time, in pieces, and it shows you "
            "the plan before it starts. It doesn't publish anything to "
            "the internet, and it doesn't touch folders you haven't "
            "chosen.",
        ],
    ),
    Topic(
        "getting-started", "Getting started",
        [
            "Pick one of the four kinds of work on the Home screen, then "
            "describe what you'd like to build in one or two sentences.",
            "The app asks a few short questions, shows you a plan, and "
            "starts building when you press Start. You can pause at any "
            "time; the app keeps what it has finished.",
        ],
    ),
    Topic(
        "writing-request", "Writing a good request",
        [
            "Say what the software should do for you, not how to write "
            "it. 'Track orders for my bakery, with a weekly summary' is "
            "better than a list of programming words.",
            "Add what matters to you: what it must show, what it must "
            "never do, and anything it should work with, like a file you "
            "already have.",
        ],
    ),
    Topic(
        "understanding-blueprint", "Understanding the blueprint",
        [
            "The blueprint is the plan. It splits your request into "
            "parts, and each part into pieces that can be built and "
            "checked on their own.",
            "Each piece has a purpose, the checks that prove it works, "
            "and what it depends on. You can change the plan before you "
            "start: skip a piece, split a big one, or add one.",
        ],
    ),
    Topic(
        "pieces", "How the app builds in pieces",
        [
            "The app builds one piece at a time. For each piece it "
            "writes the code, runs the piece's checks, and keeps the "
            "piece only if the checks pass.",
            "If a piece fails, the app tries again on its own. If it "
            "still can't finish, it stops and asks you.",
        ],
    ),
    Topic(
        "needs-you", "Needs you and what to answer",
        [
            "Sometimes the build can't decide something on its own: a "
            "choice between two ways of doing it, or a missing detail. "
            "It stops and asks you a short question.",
            "Answer in your own words; the build continues where it "
            "paused. Nothing is lost while you think.",
        ],
    ),
    Topic(
        "reading-results", "Reading the results",
        [
            "When the build finishes you see a chip: Built, Built with "
            "things to check, or Not finished.",
            "Under it, each check is listed as passed, failed or not "
            "checked, with the things the app couldn't check on its own "
            "and what it assumed. The run line tells you how to start "
            "what was built.",
        ],
        codes=["PIECE-FAILING", "FEWER-CHECKS"],
    ),
    Topic(
        "running-changing", "Running and changing your software",
        [
            "The Run screen shows how to start what was built. A "
            "command-line tool shows its commands; a website opens in "
            "your browser.",
            "To change something, ask for a change. The app plans the "
            "change in pieces, keeps what works, and makes its own copy "
            "of your project while it works.",
        ],
    ),
    Topic(
        "existing-project", "Working with an existing project",
        [
            "Open a project folder to let the app work on software you "
            "already have. It reads the project, finds the language and "
            "the checks, and runs your checks once as a starting point.",
            "The app never changes your original work; it makes its own "
            "copy of the project and works there.",
        ],
        codes=["FOLDER-NOT-ALLOWED", "CHECKS-CANT-RUN"],
    ),
    Topic(
        "staying-safe", "Staying safe: protection levels and libraries",
        [
            "The app works inside its own place on your computer and "
            "asks before it adds a library you haven't used before.",
            "The protection level decides how much the app may do "
            "without asking. You can see the allowed commands and the "
            "approved libraries in Settings at any time.",
        ],
        codes=["LIBRARY-BLOCKED", "LIBRARY-QUESTION", "COMMAND-REFUSED"],
    ),
    Topic(
        "models-computer", "AI models and your computer",
        [
            "The app runs AI models on your own computer, so nothing is "
            "sent anywhere. Smaller models run on more computers and "
            "build simpler things faster.",
            "The AI models screen shows what fits your machine and how "
            "much room each model takes.",
        ],
        codes=["MODEL-TOO-BIG", "MODEL-MISSING", "ENGINE-STOPPED"],
    ),
    Topic(
        "another-app", "Using another app",
        [
            "The app can use a program on your computer that serves AI "
            "models instead of running its own. Connect it once, and "
            "the app checks it can be reached.",
            "The connection stays on this computer; if it needs a key, "
            "the key is never written into your projects.",
        ],
        codes=["APP-UNREACHABLE", "KEY-REJECTED"],
    ),
    Topic(
        "privacy", "Privacy",
        [
            "This app never sends usage data anywhere. Your requests, "
            "your files and your projects stay on your computer.",
            "The privacy activity screen shows every connection the app "
            "made, and nothing else.",
        ],
    ),
    Topic(
        "keyboard", "Keyboard and screen reader tips",
        [
            "Every screen can be reached from the keyboard, and every "
            "button has a name a screen reader can say.",
            "Nothing depends on a shortcut alone: the same actions are "
            "always on screen.",
        ],
    ),
    Topic(
        "words", "Words used in this app",
        [
            "A piece is one step of the plan that can be built and "
            "checked on its own. A check is a small test that proves a "
            "piece works. The blueprint is the whole plan.",
            "Needs you means the build stopped to ask a question. A "
            "restore point is a saved copy of the work so far.",
        ],
    ),
    Topic(
        "your-data", "Where your data lives, and deleting it",
        [
            "Everything the app knows about you stays in your own data "
            "folders: projects you built, the AI models you downloaded, "
            "the app's settings and its database, under "
            "~/.local/share/local-agent-studio; backups of projects under "
            "the same folder; caches under ~/.cache/local-agent-studio. "
            "Nothing is copied anywhere else, and there is no account "
            "anywhere in this app.",
            "One step removes everything: press Delete my data on the "
            "About screen, confirm, and the app stops, then deletes those "
            "folders - models, projects, settings and caches alike. The "
            "app itself (installed by the package) stays.",
        ],
        codes=["DATA-DELETE"],
    ),
    Topic(
        "something-wrong", "If something goes wrong",
        [
            "Every problem message says what happened, why in one line, "
            "and what to do now. The Details line shows a short code you "
            "can look up here.",
            "If the build stops, what it finished is saved. Press Try "
            "again, or Report a problem in Settings to make a file that "
            "helps fix the cause - nothing is sent anywhere.",
        ],
        codes=["ENGINE-STOPPED", "HELPER-STUCK", "DISK-FULL"],
    ),
]


def all_topics() -> list:
    """The sixteen help topics, in the spec's order."""
    return list(TOPICS)


def find_topic(topic_id: str) -> Topic | None:
    for topic in TOPICS:
        if topic.id == topic_id:
            return topic
    return None


def topic_for_code(code: str) -> Topic | None:
    """The topic that explains a message code, for the ? button."""
    for topic in TOPICS:
        if code in topic.codes:
            return topic
    return None


def search(query: str) -> list:
    """The topics whose title or body mentions every word of the query."""
    words = [w for w in query.lower().split() if w]
    if not words:
        return list(TOPICS)
    found = []
    for topic in TOPICS:
        text = " ".join([topic.title] + topic.body).lower()
        if all(w in text for w in words):
            found.append(topic)
    return found
