# Ancalimon AI Lab

**A personal AI lab run with Codex and Claude Code: open source projects, two skills that teach agents to divide work, and a local panel that measures Codex sessions.**

| What is here? | In short |
|---|---|
| [Projects](#projects) | A Formula 1 car you can take apart, and an Istanbul built from your running programs |
| [Orchestra](#codex-and-claude) | Skills that split large jobs into packages, then check which model really ran and what it delivered. One for Codex, one for Claude Code |
| [Observation panel](#quick-start) | Which agent ran when, on which model, and how much of its input came from the cache? The answers are read from Codex session logs |

The panel only watches. You start tasks in your own tool, and they keep running when you close the panel. When you open it again, it updates the measurements of the sessions you registered. Watching makes no extra model calls.

[Türkçe](README.tr.md) · [Projects](#projects) · [Codex and Claude](#codex-and-claude) · [Quick start](#quick-start) · [Finding your way around the panel](#finding-your-way-around-the-panel) · [Reading the numbers](#reading-the-numbers) · [Roadmap](Docs/ROADMAP.md)

The panel opens in English and has a button for Turkish. The skills and the documents under `Docs` are in Turkish.

## Projects

### [Apex Atelier](https://github.com/enverkorkmaz/ApexAtelier)

[![Apex Atelier: a 2026 Formula 1 car painted ivory and orange](https://raw.githubusercontent.com/enverkorkmaz/ApexAtelier/main/docs/car.jpg)](https://github.com/enverkorkmaz/ApexAtelier)

A whole 2026 Formula 1 car that you can run, cut open and take apart in your browser, down to the piston rings. Its 100 part cards say what each part does and where its dimensions come from: an FIA rule, a calculation or a representative choice. A wind tunnel shows how the air flows around the car. This first version is coarse and finds far too little downforce.

[Watch the film](https://github.com/enverkorkmaz/ApexAtelier/blob/main/docs/film.mp4) · [Read more](https://github.com/enverkorkmaz/ApexAtelier#readme) · [How real is it?](https://github.com/enverkorkmaz/ApexAtelier/blob/main/docs/real.md)

### [The City Inside](https://github.com/enverkorkmaz/TheCityInside)

[![The City Inside: Istanbul at night, where every building is a running program](https://raw.githubusercontent.com/enverkorkmaz/TheCityInside/main/docs/city.jpg)](https://github.com/enverkorkmaz/TheCityInside)

Turns the programs running on your computer into buildings in a rainy, miniature Istanbul. The ones you use most grow into towers. The ones you close go dark but keep their address. It uses no AI and sends no data anywhere.

[Read more](https://github.com/enverkorkmaz/TheCityInside#readme)

Both projects are under the MIT License. Their code lives in their own repositories and appears here under [Projects](Projects) as submodules. To download both, run `git submodule update --init`. To download only one, name it, for example `git submodule update --init Projects/TheCityInside`. Apex Atelier downloads about 100 MB because of its film.

## Codex and Claude

The Lab was built to work with Codex. Claude Code joined on 24 December 2026 with an Orchestra skill of its own. Every commit in the two projects above lists Claude Opus 5.6 as co-author.

| | Codex | Claude Code |
|---|---|---|
| Skill | [Orchestra v1.2.1](Skills/ancalimon-orchestra/SKILL.md) | [Orchestra Claude v0.1](Skills/ancalimon-orchestra-claude/SKILL.md) |
| How to call it | `$ancalimon-orchestra` | `/ancalimon-orchestra-claude` |
| Who gets the work? | Separate `codex exec` processes | Opus, Sonnet and Haiku subagents |
| How is the real model checked? | The session's `turn_context` record | [check_models.py](Skills/ancalimon-orchestra-claude/scripts/check_models.py) |
| Measured in the panel | Yes | Not yet |

Both skills follow the same principles: small jobs are not delegated, an agent's report does not count as evidence, and the main session does the final check. To set them up, see [Codex](#working-with-orchestra-v121) and [Claude Code](#working-with-claude-code).

## Quick start

You need Windows with PowerShell, Git, Python 3.12, Node.js and npm. To watch real sessions, you also need local Codex logs under the same user account. The panel does not read Claude Code sessions. Brain and Orchestra are optional.

### 1. Run the panel

```powershell
git clone https://github.com/enverkorkmaz/AncalimonAILab.git
cd AncalimonAILab
py -3.12 -m pip install -r requirements.txt
npm ci
npm run build
py -3.12 server.py
```

Open [127.0.0.1:8742](http://127.0.0.1:8742) in your browser. The TR button in the top bar switches the panel to Turkish, and the panel remembers your choice. Next time you can start it from Windows with [Baslat.cmd](Baslat.cmd). If you change the interface source, run `npm run build` again.

> **Coming from an earlier version?** The old Fleet server may still be running on port 8741. Check that it has no active jobs, then close it from its own terminal. The new panel uses port 8742.

### 2. Register your first session

Start a task in Codex. Then open a second PowerShell window in the repository root and run this with the UUID of the session you want to watch.

```powershell
$session = Read-Host "Codex session UUID"
py -3.12 telemetry.py --session $session --project Lab --detail
```

`Lab` is a project label. You can use a short code of your own. If you run the command from inside the Codex session and `CODEX_THREAD_ID` is set, you can leave out `--session`.

### 3. Watch it work

Choose the active group on the **Live** screen. Its detail page shows the links to parent sessions, when each agent was working and where the counters come from. When the task is over, you can reach the same page through **History**. For a summary in the terminal, run `py -3.12 telemetry.py --history`.

## Finding your way around the panel

| Screen | What it shows |
|---|---|
| Overview | Active sessions, subagents, recent work and account quota |
| Live | Agents working on a shared time axis, and their parent sessions |
| History | A local detail page with its own link, recorded events, test and acceptance results |
| [Context economy](Docs/Context-Economy.md) | Call chart, turn and agent filters, where the tokens went, tool outputs |
| Telemetry | Input, cache, output and reasoning counters by model and task |
| Projects | Work grouped by project label |
| Brain | A local knowledge map, source links and receipts |
| Skills | The actual SKILL.md files in the repository, and whether Codex's skill folder links to them |

## Reading the numbers

Suppose a session used 10,000 input tokens and 8,000 of them came from the cache. Its uncached input is 2,000. If the model wrote 500 output tokens, the raw total is 10,500. Cached tokens are already part of the input, and reasoning tokens are already part of the output.

- **Session identity** keeps the cumulative counters of a session that continues under the same UUID from being added twice. When an old Fleet turn measurement is used, its source is shown separately.
- **Model and effort** come from Codex's `turn_context` record. What the Conductor declares, such as the role, the task summary and the reason for delegating, is shown separately.
- **Missing data** appears as a dash. A finished process, passing tests and an accepted task are three different results.
- **Quota** comes from the five-hour and weekly account windows when they are available. An agent's share of raw tokens does not tell you what it cost in quota.

## Working with Orchestra v1.2.1

Link the [Ancalimon Orchestra](Skills/ancalimon-orchestra/) skill into the folder where Codex looks for skills. In a new Codex session, call it with `$ancalimon-orchestra`. The main session, called the Conductor, keeps the model and reasoning effort you chose. It finishes small jobs itself. In large jobs it assigns owners before any deep research, considers delegating routine packages first, and records why it kept the ones it kept. When needed, it starts a separate `codex exec` process with an explicit model and effort.

The Conductor declares its link to independent processes with `--child`. Naming a project Orchestra does not prove that the skill was used. The [role and model guide](Skills/ancalimon-orchestra/references/roller.md) and the [recording examples](Skills/ancalimon-orchestra/references/kayit.md) explain the difference.

### Windows sandbox setup

Orchestra uses your existing `CODEX_HOME` folder and `elevated` sandbox setup for agent and experiment sessions. A [read-only preflight check](Skills/ancalimon-orchestra/scripts/check_windows_sandbox.py) stops the work if the setup record and the Windows accounts do not match. The [Windows setup guide](Skills/ancalimon-orchestra/references/operasyon.md#windows-kurulumu) explains how to apply it.

Before an experiment, save the access rules. Test directly that each arm is blocked from the other arm's files and session logs. Temporary read blocks can remain after a profile closes, so check normal project access again afterwards.

### Running tests in one call

When no new decision is needed while tests run, v1.2.1 recommends waiting for the result in the same tool call. The [verification helper](Skills/ancalimon-orchestra/scripts/verify.py) judges each check by both its exit code and its evidence of success. Skipped tests and missing results do not count as passing.

With the dependencies installed, `py -3.12 Skills/ancalimon-orchestra/scripts/verify.py --lab` runs the build, the skill and application tests and the Edge check in one command. The [testing and waiting guide](Skills/ancalimon-orchestra/references/operasyon.md#test-ve-bekleme) covers extra acceptance checks and what to do about missing results.

### Version comparisons

On 24 December 2026 we compared Orchestra versions in three small experiments. Each condition was measured once, and cache conditions were not equal. The results are therefore not evidence of quota savings.

| Experiment | Test result | Total tokens | Uncached input + output |
|---|---|---:|---:|
| Normal run and controlled failure, v1.2 → v1.2.1 | Both versions gave the expected result | 16.7% fewer | 7.7% more |
| First waiting experiment, v1.2 → v1.2.1 | Both 8/8 | 30.3% fewer | 12.6% more |
| Building an application, v1.1 → v1.2 | Both passed 45 checks | 23.7% more | 11.0% fewer |

<details>
<summary><b>Normal run and controlled failure · v1.2 and v1.2.1</b></summary>

On 24 December 2026 we ran two scenarios in four independent, read-only Sol Medium sessions. v1.2 went first in the normal run, v1.2.1 in the failure run. Both arms used the same Windows sandbox setup, and the setup record did not change.

Each version ran two independent test groups. We added a 14-second delay and 240 lines of progress output to the slow group. In the normal run both versions **passed 9/9 tests**, including the dependent check. In the failure run both reported the deliberate failure correctly, finished the independent group and did not run the check that depended on the failed group.

| Scenario | Version | Time | Model calls | Separate waits | Total tokens | Uncached input + output |
|---|---|---:|---:|---:|---:|---:|
| Normal | v1.2 | 26.43 s | 2 | 0 | 40,186 | 9,215 |
| Normal | v1.2.1 | 26.81 s | 2 | 0 | 41,663 | 9,711 |
| Controlled failure | v1.2 | 27.49 s | 3 | 1 | 60,101 | 9,010 |
| Controlled failure | v1.2.1 | 24.84 s | 2 | 0 | 41,925 | 9,926 |

Across both scenarios v1.2.1 avoided one waiting call. Total tokens **fell by 16.7%** (100,287 → 83,588), while uncached input plus output **rose by 7.7%** (18,225 → 19,637). Time went from 53.92 to 51.65 seconds. The drop in total tokens came from the failure run. In the normal run v1.2 used fewer tokens.

Each scenario ran once per version, under different cache conditions. The measurement covers running ready-made tests. It says nothing general about full Lab verification, writing code or subscription cost.

</details>

<details>
<summary><b>First waiting experiment · v1.2 and v1.2.1</b></summary>

On 24 December 2026 we ran the same eight tests, in two groups of four, in two independent, read-only Sol Medium sessions. We added a fixed 11-second delay to one group. v1.2.1 ran first, then v1.2. Each session received the main skill text and operations guide of its version.

**Both versions passed 8/8 tests.** v1.2 made a separate waiting call to get the result. v1.2.1 got the results of both groups in its first tool call.

| Measurement | v1.2 | v1.2.1 |
|---|---:|---:|
| Model calls | 3 | 2 |
| Separate waiting calls | 1 | 0 |
| Total tokens | 57,076 | 39,786 |
| Cached input | 51,004 | 32,949 |
| Uncached input | 5,823 | 6,621 |
| Output | 249 | 216 |
| Uncached input + output | 6,072 | 6,837 |
| Time | 23.8 s | 24.9 s |

In this run v1.2.1 used **30.3% fewer total tokens**, but its uncached input plus output **rose by 12.6%**. Cache conditions could not be made equal, so a single measurement cannot show quota savings. The experiment measured only waiting behaviour. The full Lab suite and `verify.py` were not part of it.

</details>

<details>
<summary><b>Building an application · v1.1 and v1.2</b></summary>

On 24 December 2026 Orchestra v1.1 and v1.2 completed the same task in separate sessions: a calculation, an API, an interface and tests. Both versions passed 45 independent checks and scored 10/10 in a blind code review.

| Measurement | v1.1 | v1.2 |
|---|---:|---:|
| Time to delivery | 344.2 s | 309.7 s |
| Model calls | 29 | 38 |
| Total tokens | 807,901 | 999,000 |
| Uncached input + output | 34,552 | 30,761 |

v1.2 finished this task 10% faster and used 23.7% more tokens in total. Both versions did the work alone, without delegating. The result does not show the effect of delegation in large jobs, or subscription cost.

</details>

[Results and limits](Docs/Orchestra/Mikro-AB-Sonuclar.md) · [The shared task and how it was measured](Docs/Orchestra/Mikro-AB.md)

## Working with Claude Code

From the repository root, link the [Orchestra Claude](Skills/ancalimon-orchestra-claude/) skill into Claude Code's skill folder.

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
New-Item -ItemType Junction -Path "$HOME\.claude\skills\ancalimon-orchestra-claude" -Target "$PWD\Skills\ancalimon-orchestra-claude"
```

In a new Claude Code session, type `/ancalimon-orchestra-claude` followed by your task. The skill opens only with this command; Claude never starts it by itself. The main session keeps the model you chose and stays responsible for the plan and for acceptance. In large jobs it gives hard packages to Opus, well-bounded work to Sonnet and bulk data work to Haiku. The [role and model guide](Skills/ancalimon-orchestra-claude/references/roller.md) explains the choices, and the [operations guide](Skills/ancalimon-orchestra-claude/references/operasyon.md) explains parallel work.

At the end, `check_models.py` compares the model requested for each subagent with the one that ran. The check relies on Claude Code's undocumented local log format and was tried with version 2.1.358. The effect of v0.1 on tokens or quota has not been measured yet.

## Where is the data kept?

| Component | What it does |
|---|---|
| [telemetry.py](telemetry.py) and [Telemetry](Lab/Backend/Telemetry/) | Read the JSONL logs you allowed, step by step, and write the measurements to the local file `.runtime/fleet.db`. |
| [Local API](Lab/Backend/api.py) | Serves observation data on `127.0.0.1` only. The panel has no way to start or stop agents or to run Git. |
| [Interface](Lab/Frontend/) | Shows timelines, history and token use with React and TypeScript. |
| [Brain connection](Lab/Backend/Brain/brain_view.py) | Opens a separate, private vault read-only. In a different setup, point the `AVENOX_BEYIN_CLI` variable to your `beyin.py`. |

Automatic refresh follows only the sessions you registered. `--discover` scans session headers more widely, so use it only where you have clear permission. Keep the private vault, session files, SQLite backups and user settings out of Git.

## Development and checks

Run these commands from the repository root. The browser test uses Microsoft Edge.

```powershell
py -3.12 -m pip install -r requirements-dev.txt
py -3.12 -m unittest discover
py -3.12 -m unittest discover -s Skills/ancalimon-orchestra/scripts
py -3.12 -m unittest discover -s Skills/ancalimon-orchestra-claude/scripts
npm run build
node Tests/smoke.cjs
git diff --check
```

[Setup and use](KULLANIM.md) · [Architecture, test evidence and rollback](Docs/Gozlem-v1.1.md) · [Orchestration research](Docs/Orchestra/Karsilastirma-v1.1.md) · Sources and licenses: [Codex skill](Skills/ancalimon-orchestra/UPSTREAM.md), [Claude skill](Skills/ancalimon-orchestra-claude/UPSTREAM.md)
