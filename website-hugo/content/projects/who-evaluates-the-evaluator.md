---
title: "Who evaluates the evaluator? Benchmarks for languages our tools barely understand"
draft: false
speakers: ["Christopher Ibe-Ekeocha"]
members: ["christopher-ibe-ekeocha"]
project_type: "speaker"
presentation_date: "2027-02-08"
presentation_time: ""
---

**Date:** Monday, February 8, 2027

**Speaker:** Christopher Ibe-Ekeocha, Founder & Head of Product, [Hypa Intelligence](https://hypaintelligence.com/) ("Who evaluates the evaluator? Benchmarks for languages our tools barely understand")

---

## Who are you?
- **Name:** Christopher Ibe-Ekeocha
- **Role:** Founder & Head of Product
- **Company:** [Hypa Intelligence](https://hypaintelligence.com/)
- **LinkedIn:** [Christopher Ibe-Ekeocha](https://www.linkedin.com/in/christopher-ibe-ekeocha/)

---

## What are you building?
At [Hypa Intelligence](https://hypaintelligence.com/), we build AI tools to help people communicate across languages, with a focus on African and other underrepresented languages. People use Hypa to translate text, follow spoken conversations, look up unfamiliar words and hear content in their own language.

We use models we’ve fine-tuned ourselves alongside models from other providers. We built [Hypa Lab](https://labs.hypaintelligence.com/leaderboard) to compare them publicly by language, and our Auto mode uses those results to choose which model to try first and which to keep as backups.

---

## The core idea
Suppose an AI voice reads an Igbo sentence perfectly and our speech recognizer gets half the words wrong. The **voice** loses points. Our leaderboard warns readers about the judge’s accuracy in Igbo. What should Auto do with that same warning?

---

## What’s working and what isn’t?
- **Recognizing speech.** Meta’s Omnilingual 3B model had a 67% word error rate on the 172 Hypa Voices samples we tested. Tiv and Efik were unsupported. Most languages had fewer than 12 sentences, while English alone accounted for 73.
- **Grading voices.** Our fine-tuned Whisper transcribes each clip, UTMOSv2 rates naturalness and a third model checks the language. Even on *human* speech, after excluding 40 notes mistaken for transcripts, Whisper’s character error rate was 36% in Hausa, 38% in Yoruba, 59% in Igbo and 72% in Igala.
- **Checking the judge.** On 135 human recordings, UTMOSv2 averaged 2.09 out of 5 for naturalness. One listener averaged 3.81. Their scores correlated weakly (0.29). We still need multiple native listeners to rate synthetic voices. Our licensing review also left the terms for UTMOSv2’s pretrained weights unresolved.
- **Choosing a model.** Auto normally tries models ranked for the requested language before those with only an overall score. We penalize small samples, but that can’t fix a biased judge.

---

## Open questions *(this is key)*
1. With a dozen sentences and a few hours of native speakers’ time, how would you build a test that could change which model you ship?
2. At 67% word error, what task, if any, would you trust Meta’s model with? What evidence would justify fine-tuning Whisper instead?
3. When should a score be good enough to publish with a warning but too weak to let Auto choose a voice?

---

## Spicy takes
I’d rather publish a flawed benchmark with an honest warning than publish nothing. I also think word and character error rates are the wrong yardsticks for tonal languages.

---

## If we only discuss one thing, it should be:
Imagine two Igbo speakers prefer voice B, but our benchmark ranks voice A first. **Which voice should Auto play tomorrow, and what would change your mind?**

---

*Mond(AI)y Coffee · mondaiycoffee.com*
