# Tamil Call Transcription

**Turns noisy Tamil-English phone calls into transcripts that show which words to trust.**

Take-home assignment for ViH Labs · Vishnu Karthik · December 2026

[Results](#results) · [Quick start](#quick-start) · [Reading a transcript](#reading-a-transcript) · [How it works](#how-it-works) · [Evaluation](#evaluation) · [Design decisions](#design-decisions) · [Limitations](#limitations) · [Roadmap](#roadmap)

## Objective

Customers on these calls speak fast, in regional Tamil mixed with English, over phone lines with background noise. Speech recognition makes mistakes there, and the mistakes still read like normal sentences. A wrong amount, a wrong date or a "will pay" that nobody said can go unnoticed.

This project has three goals:

1. **Transcribe** both sides of a call, with the time of every turn.
2. **Flag** every word that the speech models do not agree on, so that a person can check those places instead of the whole call.
3. **Measure** the accuracy on the 20 clips, including the calls where the system fails.

**Approach:** two speech models, Sarvam saaras:v4 (a paid API) and kili (an open model that runs on a CPU), make three readings of everything the customer says. The program compares the readings word by word, keeps the majority and flags every difference.

## Results

| Measure | Result |
|---|---|
| Word error rate, 17 normal calls | **16.9%** (Sarvam alone 17.9%, kili alone 21.0%) |
| Words without a flag | **95% correct** (649 of 685) |
| Flagged words | 69% correct (226 of 328) |
| Amounts, numbers and dates | 53 of 63 correct. Of the 10 errors, 4 are flagged, and none of the other 6 is a wrong amount |
| Calls that fail | 2 of 19, where other people talk in the background (word error rate 92.2%) |
| Speed and cost | About 35 seconds and ₹1 per call on 2 CPU cores, without a GPU |

Word error rate (WER) is the number of wrong, missing and extra words divided by the number of words in the correct text. Lower is better. It is measured on the customer's side, and spelling variants of the same word count as correct ([how words are compared](#how-words-are-compared)).

| Deliverable | Location |
|---|---|
| Transcripts of the 20 clips | [`transcripts/`](transcripts/) |
| Accuracy results, call by call | [`results/accuracy.md`](results/accuracy.md) |
| Approach, failures and next steps on one page | [`NOTE.md`](NOTE.md) |

## Quick start

Requirements: Python 3.10 or newer, about 3 GB of disk space and 4 GB of free memory.

```bash
git clone https://github.com/vishnu1234555/tamil-call-stt.git
cd tamil-call-stt
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then add your Sarvam API key to .env
```

Put the recordings in a folder named `calls/` and run:

```bash
python run.py calls/
```

| Command | Purpose |
|---|---|
| `python run.py calls/` | Transcribe every recording in the folder. Writes `transcripts/<call>.txt` and `.json` |
| `python run.py calls/ --free` | Use only the open model. No API key, and no data leaves the machine |
| `python run.py calls/ --customer right` | For recordings with the customer on the right channel. The default is left, as in the 20 clips |
| `python run.py call.wav --out folder/` | Transcribe one recording into another folder |
| `python score.py` | Compare `transcripts/` with `data/correct_text.csv` and write `results/accuracy.md` |
| `python -m pytest` | Run the 32 tests. No API key needed |

The first run downloads the kili model (2.4 GB). Every model answer is saved in `cache/`, so a second run is quick and costs nothing.

To score new recordings, add their correct text to `data/correct_text.csv`, one row for each reply. The columns are `call` (file name without the ending), `start`, `end`, `text` and `how` (write `typed from zero`).

## Reading a transcript

This example is from `call_fd7eca9cd28f`:

```
[0:24] Customer: [monday clear ஆயிடும்]
[0:37] Customer: madam [monday] clear ஆயிடும்

Listen to these first (a number, a day or a yes/no differs):
[0:37] day: மண்டை | monday | monday
```

Here the customer says "Monday". One of the three readings has மண்டை, which means "head". The other two win the vote, and the word is flagged.

| In the transcript | Meaning | Correct in the test |
|---|---|---|
| No flag | All three readings agree | 95% |
| `[words in brackets]` | The readings differ | 69% |
| "Listen to these first" | A list at the end with every place where a number, a day or a yes/no differs | |
| "DO NOT TRUST this transcript" | A warning at the top when the readings agree on fewer than 40 of 100 words | |

The `.json` file has the same lines, the three full readings and the votes for every word.

## How it works

```mermaid
flowchart LR
    REC["Call recording<br/>2 channels"]
    REC -->|customer| VAD["Silero VAD<br/>finds each reply"]
    REC -->|bot| LOUD["Cut by loudness"]
    VAD --> S["Short pieces<br/>one reply each"]
    VAD --> L["Long pieces<br/>up to 25 seconds"]
    S --> K1["kili"]
    L --> K2["kili"]
    L --> SV["Sarvam"]
    K1 --> V{"Word-by-word<br/>vote"}
    K2 --> V
    SV --> V
    LOUD --> SB["Sarvam"]
    V --> T["Transcript<br/>with flags"]
    SB --> T
```

| Step | File | What happens |
|---|---|---|
| 1. Split | `cut.py` | Separates the two channels. Silero VAD, a small model that detects speech, finds each customer reply |
| 2. Cut two ways | `cut.py` | Short pieces hold one reply. Long pieces join replies up to 25 seconds, because a model guesses better with more context |
| 3. Transcribe | `stt.py` | kili hears both kinds of pieces, and Sarvam hears the long ones. That makes three readings |
| 4. Compare | `words.py` | Decides whether two readings have the same word |
| 5. Vote | `vote.py` | Two matching readings win. If all three differ, Sarvam's reading is used. Every difference is flagged |
| 6. Write | `run.py` | Puts both sides in order of time and writes the `.txt` and `.json` files |

## Evaluation

### Test data

- The 20 clips are 19 different calls, 43 minutes in total. `call_fd7eca9cd28f` is there twice and is counted once.
- 2 calls have other people talking in the background. They are reported separately. The other 17 are called normal calls here.
- I made the correct text by hand for the customer's side. For the normal calls, 6 were typed from scratch by ear, and 11 were corrected on a page that already showed the models' text.

### Accuracy

WER in %, on the customer's side:

| Calls | Count | Words | kili alone | Sarvam alone | **This system** |
|---|---|---|---|---|---|
| "Good calls" folder | 5 | 250 | 14.8 | 14.4 | **10.4** |
| "Bad calls" folder, normal calls | 12 | 770 | 23.0 | 19.1 | **19.0** |
| **All normal calls** | 17 | 1,020 | 21.0 | 17.9 | **16.9** |
| Calls with background speakers | 2 | 245 | 100.0 | 89.8 | 92.2 |

`results/accuracy.md` shows the same numbers for every call, under the name "wrong in 100".

### Can the flags be trusted?

| Agreement (normal calls) | Words | Correct |
|---|---|---|
| All three readings agree, no flag | 685 | 95% |
| Two of three agree, flagged | 149 | 79% |
| All three differ, flagged | 179 | 61% |

The customers said 63 amounts, numbers and dates. 53 are right, and 4 are wrong or missing but flagged. The other 6 have no flag: 3 were said twice and written once, 1 has a different ending, 1 is a missed "today", and 1 is "that day" instead of "today".

### How words are compared

The models and the correct text often spell the same word differently, such as `medical` and `மெடிக்கல்`. `words.py` treats these as one word and accepts small spelling differences. Numbers, days and payment verbs must match exactly: 5,000 is never 6,000, and "paid" is never "will pay".

If every word must have exactly the same spelling, the same transcripts score 38.3% on the normal calls, against 40.1% for kili and 57.9% for Sarvam.

### What these numbers do not prove

- **The vote is a small gain in accuracy.** It is 1.0 point better than Sarvam alone on the normal calls. On the 6 calls typed from scratch, Sarvam alone is better (17.1% against 18.3%). The main benefit is the flags, which a single model cannot give.
- **The correct text favours the models.** In 11 of the 17 normal calls it was corrected from their output, so only the 6 typed calls are a strict test.
- **The sample is small.** As a check, the best of 31 setups was chosen on 16 calls and tested on the one left out, for each of the 17 calls. WER went up by 0.5 points. For new normal calls I expect 13% to 21%.
- **Two things were not measured:** the bot's side, and names on their own.

## Design decisions

### Speech models

Eleven models were tested, first on 235 public Tamil clips (32 minutes, from the test part of SPRING-INX). Models that were clearly behind there were not scored on the ViH calls. WER in %:

| Model | Access | Public clips | ViH normal calls | Decision |
|---|---|---|---|---|
| **Sarvam saaras:v4** | API, ₹0.49 per minute | 22.3 | 17.9 | **Used.** Most accurate single model |
| **kili** (NVIDIA Parakeet, trained further on Tamil) | Open | 24.7 | 21.0 | **Used.** Runs on a CPU, gives word times and can be trained further |
| hima-asr | Open | 24.1 | 23.0 | Not used. As a third model it changes WER only from 16.4 to 16.2, and it needs PyTorch |
| Gemini Transcribe 1 | API | 22.7 | not run | Not used. No better than Sarvam, and the free tier does not allow personal data |
| indic-transcribe-core and flex | Open, login needed | 27.5 and 29.2 | 32.7 and 33.3 on the 6 typed calls, kili 28.4 | Not used. Less accurate |
| IndicConformer | Open | 31.8 | not scored | Not used. Less accurate |
| Gemini Helium (general model) | API | 36.0 | not run | Not used. It got 14 clips in one request, so this score is unfair to it |
| Whisper large-v2, trained on Tamil | Open | 40.8 | not scored | Not used. Less accurate |
| Qwen3, trained on Tamil | Open | 46.6 (184 clips) | not scored | Not used. Less accurate |
| Whisper large-v3 | Open | 53.3 | not scored | Not used. Less accurate |

kili's training data includes SPRING-INX, so its public score may be a bit too good. The public scores come from an earlier version of `words.py`. The final version changes the open models by 0.4 at most. Sarvam and Gemini could not be scored again.

### Processing steps

| Option | What the test showed | Decision |
|---|---|---|
| Voice activity detection (Silero VAD) | Customers talk for 12 of the 43 minutes. The VAD keeps the other 31 minutes away from the models and makes Sarvam almost 3 times cheaper on this side | **Used** |
| Joining replies into long pieces | 155 of 386 replies are shorter than 1 second. With long pieces, Sarvam goes from 22.7 to 17.9 and kili from 26.7 to 21.0 | **Used** |
| Keeping the short pieces too | They fail in other places than the long ones. Three long readings give 17.6, two long and one short give 16.4 | **Used** |
| Number of models | One gives 17.9, two give 16.4, three give 16.2. One model alone has nothing to disagree with, so it cannot flag words | **Two** |
| Noise reduction | The text got worse | Not used |
| Voice check that keeps only the customer | With kili on short pieces, the noisiest call improves from 155 to 94. But the normal calls lose 98 of 268 real replies and get 2.4 points worse | Not used |
| A list of 50 loan and hospital words for Sarvam | One word better in 6 calls, slightly worse in the other 11 | Not used |
| A language model that picks between the readings | 1.3 points worse than the vote on the 6 typed calls, and 8 minutes for 282 replies | Not used |
| Training kili on these calls | 12 minutes of speech is too little, and calls used for training cannot prove the accuracy | Next step |

These scores are from the experiments on the 17 normal calls. The final program scores 16.9 and not 16.4, because kili's text for some short pieces was different in the two runs. I have not found the reason yet.

### Accuracy, speed and cost

| Need | Mode | WER | Speed | Cost per call |
|---|---|---|---|---|
| Best text after the call | `python run.py calls/` | 16.9% | About 35 seconds per call on 2 CPU cores | About ₹1 |
| No data leaves the servers | `python run.py calls/ --free` | 21.0% | Almost 3 times faster than the audio, on 2 CPU cores | Free |
| Text during a live call (tested, not in this repository) | Sarvam alone, reply by reply | 22.7% | About 1.2 seconds per reply | About ₹1 |

### Building an in-house model

Of the models tested, kili is the best starting point for an in-house model. It is already close to Sarvam (21.0% against 17.9%), it can run on ViH's own servers, and it can be trained on ViH's calls. I found no way to train Sarvam's model through its API.

It needs data first. Published results with similar models show how much that matters:

| Model and training data | WER before | WER after |
|---|---|---|
| NVIDIA NeMo, 50 hours of Hindi call-centre calls ([paper](https://arxiv.org/abs/2606.18659)) | 44.4% | 23.3% |
| Whisper Medium, 100 hours of call-centre calls ([paper](https://arxiv.org/abs/2506.03681)) | 14.8% | 12.2% to 13.3%, depending on how the hours were picked |
| Whisper Base, 20 hours of earnings calls ([paper](https://arxiv.org/abs/2407.17874)) | 16.4% | 17.4%, so it got worse |

I would start with at least 50 hours of ViH calls with correct text, and test on calls that the model has never heard.

## Limitations

- **Background speakers.** The VAD detects speech, not who is speaking, so the words of other people get into the transcript. Of the 2 failed calls, `call_3698c6957e02` gets the "DO NOT TRUST" warning and `call_83066804f95f` does not.
- **All readings can be wrong together.** 5% of the words without a flag are still wrong.
- **One-channel recordings.** They work, but both voices are mixed in the text.
- **Live calls.** The program reads finished recordings. It does not stream.

## Roadmap

1. Type the other 11 normal calls from scratch, so that the whole score is a strict test.
2. Collect at least 50 hours of ViH calls with correct text and train kili on them.
3. Use the voice check only on pieces longer than 1.5 seconds. In the test it lost 3 of 105 real replies there.
4. For live calls, send the last few replies together with the new one, so that the model still has context.

## Repository structure

```
run.py          recordings in, transcripts out
cut.py          channel split, speech detection, short and long pieces
stt.py          kili and Sarvam, with retries and saved answers
words.py        rules for "is this the same word?"
vote.py         alignment, vote and flags
score.py        accuracy report
tests/          32 tests
data/           correct text for the 19 calls
transcripts/    output for the 20 clips
results/        accuracy tables
models/         Silero VAD model and its licence
NOTE.md         short note: approach, failures, next steps
```

## Data and licences

- **Keys** are read from `.env`, which is not in the repository. Neither is the audio.
- **Personal data.** The transcripts contain names, loan amounts and health details, so this repository should stay private.
- **Where the calls were processed:** Sarvam's API and a private Google Colab session. The Gemini models were tested only on public clips.
- **AI assistance.** I used Claude for research, code and tests, and it has seen the text of the calls.
- **Third-party work:** [kili](https://github.com/shrirajh/parakeet-tamil-kili) (code Apache-2.0, weights CC BY-SA 4.0) and [Silero VAD](https://github.com/snakers4/silero-vad) (MIT). A trained version of kili has to keep the same licence if it is published.
