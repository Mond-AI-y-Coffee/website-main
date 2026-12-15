---
title: "Can you tell an AI coding agent will fail before it writes any code?"
draft: false
speakers: ["Arshia Bajaj"]
members: ["arshia-bajaj"]
project_type: "speaker"
presentation_date: "2026-12-21"
presentation_time: ""
---

**Date:** Monday, December 21, 2026

**Speaker:** Arshia Bajaj, high school researcher ("Can you tell an AI coding agent will fail before it writes any code?")

---

## Who are you?
- **Name:** Arshia Bajaj
- **Role:** High school senior, independent researcher
- **Company:** Independent

---

## What are you building?
A small study of why AI coding agents build the wrong thing. Before the agent writes any code, I ask it to restate the task five separate times, then measure how much those restatements disagree. I'm testing whether that disagreement predicts failing code better than the agent's own confidence score or its self-critique.

---

## The core idea
AI agents only see the words I type, not the picture in my head. At my hackathon project Anact Ortho, I pictured a live AI basketball trainer with a built-in referee that watches you play. Cursor built something different, and I ended up with a basic version of what I imagined.

---

## What's working / not working
- **Working:** The prompts are written and versioned, and every change and the reason for it is logged in a dated lab notebook and git history.
- **Not working (yet):** I don't have results yet; the first 40-task pilot starts this month. I also haven't settled how to score "disagreement" — two restatements can use different words but mean the same thing. And benchmark tasks are much cleaner than messy real requests like mine for Anact Ortho.

---

## Open questions *(this is key)*
- When an agent's five readings of my request disagree, should it stop and ask me, or quietly try again?
- If several different models all misread a task the same way, is that proof the request itself is unclear, and the agent should ask instead of guessing?
- If the agent showed me its five readings and I picked one, would that one click fix more failures than any automatic check? How often would none of the five match what's in my head?

---

## Spicy takes *(optional but encouraged)*
Agents should ask more questions, even if it annoys users. Better prompting won't fix misunderstandings; the tools have to change.

---

## If we only discuss one thing, it should be:
When an AI agent's readings of your request disagree, should it stop and ask you to pick, or just try again? And can comparing several different models tell it which one to do?

---

*Mond(AI)y Coffee · mondaiycoffee.com*
