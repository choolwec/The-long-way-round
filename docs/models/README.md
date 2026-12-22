# Detailed models, made by agents

Nine agents in the cloud each make one part of the game's models at the same time. They run in Claude Console (Claude Managed Agents), paid for by the owner's Console account. Claude Code on the laptop starts them, collects their work and merges what is good.

**The time is limited.** The credits that pay for this have an end time, which the owner gives in the prompt. So this comes **before** the testing and optimising in `HANDOVER.md`: start the agents first, and get the game building while they work.

| File | What |
|---|---|
| `STANDARD.md` | The rules every model keeps to |
| `jobs/` | One page for each agent, with the files that are its own |
| `../../tools/agents/run.sh` | Starts, watches, collects and stops the agents |
| `../../tools/models/` | The helper for making models, and two examples |

## Steps for Claude on the laptop

Run everything in Git Bash, which comes with Git, from the folder of the game.

**1. Get the program.** `tools/agents/run.sh install` downloads version 2.24.0 of `ant`, Anthropic's command line tool, from its GitHub releases into `.agents`, and compares it with a known checksum. Tell the owner before running it. The official guide describes only WSL for Windows; the release also holds this Windows program, but it has not been tried on the laptop. If it does not run, use WSL as the [guide](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart) shows.

**2. The owner signs in.** `tools/agents/run.sh login` opens the browser. The owner chooses the Console organisation that has the credits and agrees. No key is made. **Never ask for a key, password or token, and never accept one in the chat.**

- The script keeps this sign-in in a folder of its own, `.long-way-round-agents` in the home folder, so that Claude Code does not find it. Otherwise Claude Code could go over to it, and bill to the Console, when its own sign-in ends ([how it chooses](https://code.claude.com/docs/en/authentication)). For the same reason never run `ant auth login` by itself, and do not set `ANTHROPIC_PROFILE` or `ANTHROPIC_API_KEY`.
- Ask the owner to look at [Billing](https://platform.claude.com/spending/billing) and tell you the amount left and the exact end time, with its time zone, and at [Limits](https://platform.claude.com/spending/rate-limits) for the tier and monthly spending limit. If other money or a card is on the account, ask how far the total may go. The limits below stop each job, not the account.

**3. Make the agent.** `tools/agents/run.sh setup`

**4. Start with one**, `tools/agents/run.sh start vehicles 60`, and after about five minutes look at `run.sh status` and `run.sh log vehicles`. When it is reading the job and running setup, start the rest, a minute or two apart, in this order. Lower the limits if their sum is more than the owner has agreed to.

| Order | Job | Spending limit, USD | Expected use, USD (estimate) |
|---|---|---|---|
| 1 | `vehicles` | 60 | 15 to 45 |
| 2 | `trees` | 40 | 10 to 30 |
| 3 | `homes` | 50 | 15 to 40 |
| 4 | `centre` | 50 | 15 to 40 |
| 5 | `landmarks` | 60 | 15 to 45 |
| 6 | `street` | 40 | 10 to 30 |
| 7 | `surfaces` | 45 | 10 to 35 |
| 8 | `yards` | 45 | 10 to 35 |
| 9 | `life` | 30 | 5 to 20 |

The estimates have not been tested. They assume 300 to 900 steps a job, each reading about 120,000 remembered tokens, and 0.3 to 1 million written tokens, at the [prices](https://platform.claude.com/docs/en/about-claude/pricing) of Claude Opus 5.6 on 22/12/2026: USD 4 for a million tokens in, 20 out, 0.20 remembered. Running time adds USD 0.08 an hour. After the first hour, use the real figures from `run.sh status` instead.

**5. Collect every 20 to 30 minutes**, and more often near the end time: `tools/agents/run.sh fetch all`. Each job lands in its own branch, `models/<job>`. This is the only copy outside the cloud. It is not known whether files can still be fetched after the credits end, so do not wait. The agents have no access to GitHub and need no token: they put their commits in a file, and the script collects it.

**6. Look at the first results** within the hour: `cargo run --release -p lwr-render --example models -- pics folder:vehicles`. If something is wrong for every model, say so at once: `run.sh say vehicles "The wheels float above the ground"`.

- A job that has stopped with `budget_reached` goes on when its limit is raised: `run.sh limit vehicles 80`.
- A job that ended early (`end_turn`) can go on: `run.sh say trees "Improve the three weakest models, then make the plants"`.
- A session in the state `terminated`, or one that stopped with anything else, is best started again after fetching: remove `.agents/session-<job>` and start it. It begins from `main`, so merge its fetched work into `main` first, or start it with `BRANCH=<a pushed branch>`.
- With money and time left over, send the finished ones back for another round. Do not start work for the sake of spending.

**7. Before the end time**, fetch everything, then `run.sh stop <job>` for each and `run.sh fetch all` once more. When all is collected, `run.sh logout`.

## Merging

On a branch from `main`, `detailed-models`, one job at a time, in the order of the table. The agents do not touch each other's files, so conflicts should be few.

1. `git merge models/<job>`
2. `cargo test --release --workspace`: all pass, among them the test of the standard.
3. The table of `--example models` shows no line with `WRONG`.
4. Pictures of `two-years.lwr` high up and in a street, by day and by night, next to the same with `LWR_DETAIL=0`. Keep what is better, and leave out single models that are not, by deleting their file: the old drawing comes back.
5. The triangle total that `play` prints with each picture. Aim for under 5 million in the busiest view.
6. The speed on this laptop, with step 3 of `HANDOVER.md`, detailed models on and off. **Smoothness comes before looks.** If they cost too much: bring the distances in `Renderer` closer, thin out `near` and `far`, or turn `detailed` off for the lowest preset or by default.
7. Show the owner before and after, and merge into `main` when they agree. Record it in `docs/DECISIONS.md`, `docs/PROGRESS.md` and the news in the game.

Treat what the agents write as a draft: read the Rust they changed before running or merging it.
