# Tamil Call Transcription

**Turns noisy Tamil-English phone calls into transcripts that show which words to trust.**

Take-home assignment for ViH Labs, not for public sharing · Vishnu Karthik · December 2026

[Results](#results) · [Quick start](#quick-start) · [Reading a transcript](#reading-a-transcript) · [How it works](#how-it-works) · [Evaluation](#evaluation) · [Design decisions](#design-decisions) · [Cost and vendor lock-in](#cost-and-vendor-lock-in) · [Changing the code](#changing-the-code) · [What fails](#what-fails)

## Objective

Customers on these calls speak fast, in regional Tamil mixed with English, over phone lines with background noise. Speech recognition makes mistakes there, and the mistakes still read like normal sentences. A wrong name, a wrong amount or a "will pay" that nobody said can go unnoticed.

This project has three goals:

1. **Transcribe** both sides of a call, with the time of every turn.
2. **Flag** every word that the speech models do not agree on, so that a person can check those places instead of the whole call.
3. **Measure** the accuracy on the 20 clips, including the calls where the system fails.

**Approach:** two speech models, Sarvam saaras:v4 (a paid API) and kili (an open model that runs on a CPU), make three readings of everything the customer says. The program compares the readings word by word, keeps the majority and flags every difference.

### Where to find each part of the assignment

| The assignment | This repository |
|---|---|
| Does it work, including on unseen clips? | [Quick start](#quick-start) and [New clips](#new-clips) |
| Can you prove it? | [Evaluation](#evaluation) and [`results/accuracy.md`](results/accuracy.md) |
| Why this approach? | [Design decisions](#design-decisions): 11 speech models and 10 processing options, with the result of each |
| Do you own it? | [How it works](#how-it-works) and [Changing the code](#changing-the-code) |
| Transcripts for the 20 clips | [`transcripts/`](transcripts/) |
| Short note: approach, what failed, what next | [`NOTE.md`](NOTE.md) |

## Results

| Measure | Result |
|---|---|
| Mistakes as a percentage of the total words (WER), 17 normal calls | **16.9%** (Sarvam alone 17.9%, kili alone 21.0%) |
| Words without a flag | **95% correct** (649 of 685) |
| Flagged words | 69% correct (226 of 328) |
| Amounts, numbers and dates | 52 of 63 correct. Of the 11 errors, 4 are flagged, and none of the other 7 is a wrong amount |
| Names said by the customer | 3 of 4 correct, and the wrong one is flagged |
| Names said by the bot | The lender's name is wrong in 6 of 16 calls, and its app's name all 7 times. The bot's side has no flags |
| Calls that fail | 2 of 19, where other people talk in the background (mistakes: 92.2%) |
| Speed and cost | About 35 seconds and ₹1 per call on 2 CPU cores, without a GPU |

**How to read the score:** the word error rate (WER) is the number of mistakes as a percentage of the total words, which are all the words that the customers said. A mistake is a wrong, a missing or an extra word. The 17 normal calls have 1,020 words in total and this system made 172 mistakes: 172 ÷ 1,020 = 16.9%. Lower is better. WER can go above 100%, because extra words count as mistakes too. Spelling variants of the same word count as correct ([how words are compared](#how-words-are-compared)).

## Quick start

You need [Git](https://git-scm.com/downloads), Python 3.10 or newer, about 3 GB of disk space and 4 GB of free memory. With [Docker](#docker) you do not need Python.

### Linux and macOS

```bash
git clone https://github.com/vishnu1234555/tamil-call-stt.git
cd tamil-call-stt
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### Windows (Command Prompt)

```bat
git clone https://github.com/vishnu1234555/tamil-call-stt.git
cd tamil-call-stt
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

### Run

1. Open `.env` and add your [Sarvam API key](https://dashboard.sarvam.ai) after `SARVAM_API_KEY=`. With `--free` no key is needed.
2. Put the recordings in a folder named `calls`.
3. Run this command. It is the same on Linux, macOS and Windows:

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
| `python -m pytest` | Run the 33 tests. No API key needed |

The first run downloads the kili model (2.4 GB). Every model answer is saved in `cache/`, so a second run is quick and costs nothing.

### Docker

```bash
git clone https://github.com/vishnu1234555/tamil-call-stt.git
cd tamil-call-stt
cp .env.example .env
docker build -t tamil-call-stt .
docker run --rm -v "${PWD}:/app" -v kili-model:/models tamil-call-stt run.py calls/
```

Before the last command, add your key to `.env` and put the recordings in `calls`, as in steps 1 and 2 above. The commands are for Linux, macOS and Windows PowerShell. In the Windows Command Prompt, write `copy` in place of `cp` and `%cd%` in place of `${PWD}`.

- The image holds only Python and the packages. The code, the recordings and the key stay in the project folder, so nothing private gets into the image.
- Every other command works too. Write `score.py` or `-m pytest` in place of `run.py calls/`.
- Docker Desktop needs at least 4 GB of memory for containers.

### If something does not work

| Problem | Fix |
|---|---|
| Ubuntu or Debian: `venv` fails | `sudo apt install python3-venv` |
| macOS: `python3 --version` shows less than 3.10 | Install a newer Python, for example with `brew install python` |
| Mac with an Intel chip | Use Python 3.10 to 3.13. `onnxruntime` has no version for 3.14 there |
| Windows PowerShell does not run `activate` | Use the Command Prompt, or run `Set-ExecutionPolicy -Scope Process RemoteSigned` first |

**Tested:** a clean install on Linux with Python 3.12, the Docker image, and the Windows steps with Windows Python 3.11 under Wine. macOS is not tested, but every package has a ready-made build for it.

### New clips

- **Formats:** `.wav`, `.mp3`, `.flac`, `.ogg` and `.opus`, at any sample rate.
- **Channels:** the customer on the left and the bot on the right, as in the 20 clips. With one channel the program still works, but both voices are mixed in the text.
- **What to expect:** about 13% to 21% mistakes (WER) on calls like the 17 normal ones. If other people talk in the background, expect it to fail.
- **What to check first:** the line at the top of the transcript, which says how many words the readings agree on, and then the list at the end.
- **Errors:** if one call fails, the others still run, and the program names the failed one.

To score new clips, add their correct text to `data/correct_text.csv`, one row for each reply. The columns are `call` (file name without the ending), `start`, `end`, `text` and `how` (write `typed from zero`).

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

The program is **6 Python files, about 800 lines**. You start two of them. `run.py` calls `cut.py`, `stt.py` and `vote.py`, in that order, for every recording. `vote.py` asks `words.py` whether two words are the same. `score.py` runs separately, after `run.py`.

| Step | File | Gets | Gives back |
|---|---|---|---|
| 1. Cut | `cut.py` | A recording with two channels | The customer's replies as short pieces, the same replies joined into long pieces of up to 25 seconds, and the bot's parts |
| 2. Listen | `stt.py` | One piece of sound | Its text. kili hears the short and the long pieces, and Sarvam hears the long ones. That makes three readings |
| 3. Compare | `words.py` | Two words | Whether they are the same word |
| 4. Vote | `vote.py` | The three readings | One text. Two matching readings win. If all three differ, Sarvam's reading is used. Every difference is flagged |
| 5. Write | `run.py` | The voted text and the bot's text | A `.txt` file to read and a `.json` file with all the details |
| 6. Score | `score.py` | The transcripts and the correct text | The accuracy tables in `results/accuracy.md` |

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

Silero VAD is a small model that detects speech. Long pieces help because a speech model guesses better when it hears more of the conversation.

## Evaluation

### Test data

- The 20 clips are 19 different calls, 43 minutes in total. `call_fd7eca9cd28f` is there twice and is counted once.
- 2 calls have other people talking in the background. They are reported separately. The other 17 are called normal calls here.
- I made the correct text by hand for the customer's side. For the normal calls, 6 were typed from scratch by ear, and 11 were corrected on a page that already showed the models' text.

### Accuracy

Mistakes as a percentage of the total words (WER). Total words are all the words that the customers said. Lower is better.

| Calls | Total words | Mistakes by kili alone | Mistakes by Sarvam alone | **Mistakes by this system** |
|---|---|---|---|---|
| 5 from the "good calls" folder | 250 | 14.8% | 14.4% | **10.4%** |
| 12 from the "bad calls" folder | 770 | 23.0% | 19.1% | **19.0%** |
| **All 17 together** | 1,020 | 21.0% | 17.9% | **16.9%** |

**Where 16.9% comes from:** these 17 calls have 1,020 words in total. This system made 172 mistakes (wrong, missing or extra words). 172 is 16.9% of 1,020.

**2 more calls fail.** Other people talk in the background there. These 2 calls have 245 words in total, and for all three the mistakes are about 90% to 100% of that.

`results/accuracy.md` shows the same numbers for every call, under the name "wrong in 100".

### Can the flags be trusted?

| Agreement (normal calls) | Words | Correct |
|---|---|---|
| All three readings agree, no flag | 685 | 95% |
| Two of three agree, flagged | 149 | 79% |
| All three differ, flagged | 179 | 61% |

On the 6 calls typed from scratch, the strict test, words without a flag are 89% correct (117 of 132) and flagged words 73% (36 of 49). None of the 15 wrong words without a flag is an amount, a date or a changed yes/no.

The customers said 63 amounts, numbers and dates. `score.py` counts 53 as right, but one of them is wrong when a person reads it: "Sunday" became சந்தை ("market"), without a flag. Of the other 10, 4 are wrong or missing but flagged. The last 6 have no flag: 3 were said twice and written once, 1 has a different ending, 1 is a missed "today", and 1 is "that day" instead of "today".

### Names

- **Customer's side.** In the 17 normal calls the customers say 4 place names and no person's name. 3 are correct. The wrong one, நெய்வேலி (Neyveli), became நயவலி and is flagged. 4 names are too few to prove anything.
- **Bot's side.** It has only one reading, from Sarvam, so it has no flags. The bot opens 16 of the calls with the lender's name. 10 transcripts have it right, and 6 have Sola, Zola or Solar. The name of the lender's app comes 7 times, and it is wrong every time. These are wrong names that look fluent, and the program does not catch them. The bot is software, so its exact words should already be saved where it runs. Using them is the safest fix.

### How words are compared

The models and the correct text often spell the same word differently, such as `medical` and `மெடிக்கல்`. `words.py` treats these as one word and accepts small spelling differences. Numbers, days and payment verbs must match exactly: 5,000 is never 6,000. In the assignment's example, கட்டல ("haven't paid") never matches கட்டிட்டேன் ("paid") or கட்டிடுவேன் ("will pay").

The rule is sometimes too kind. In the normal calls it accepted 209 words with another spelling. Read one by one, 9 of them are a different word. For example, குடுக்கேன் ("I give") became குடிக்கேன் ("I drink"). "Sunday" got through because its ending was written as a separate word. The effect on the WER of the 17 normal calls:

| Way of counting | kili alone | Sarvam alone | This system |
|---|---|---|---|
| With the spelling rule, as everywhere in this README | 21.0% | 17.9% | **16.9%** |
| The same, but the different words count as errors | 21.5% | 18.5% | **18.0%** |
| Every word must have exactly the same spelling | 40.1% | 57.9% | **38.3%** |

### What these numbers do not prove

- **The vote is a small gain in accuracy.** It is 1.0 point better than Sarvam alone on the normal calls, or 0.5 when the different words above count as errors. On the 6 calls typed from scratch, Sarvam alone is better (17.1% against 18.3%). The main benefit is the flags. Sarvam's API gives no score for how sure it is of a word, so the program compares readings. kili has such a score, and it was tested against the flags ([result](#processing-steps)).
- **The correct text favours the models.** In 11 of the 17 normal calls it was corrected from their output, so only the 6 typed calls are a strict test.
- **The sample is small.** As a check, the best of 31 setups was chosen on 16 calls and tested on the one left out, for each of the 17 calls. WER went up by 0.5 points. For new normal calls I expect 13% to 21%.
- **Not measured:** the bot's side apart from the names, and how the accuracy changes with the dialect.

## Design decisions

### Speech models

Eleven models were tested, first on 235 public Tamil clips (32 minutes, from the test part of SPRING-INX). Models that were clearly behind there were not scored on the ViH calls. Every name links to the model's page. The scores are the mistakes as a percentage of the total words (WER):

| Model | Access | Public clips | ViH normal calls | Decision |
|---|---|---|---|---|
| **[Sarvam saaras:v4](https://docs.sarvam.ai/api/api-guides-tutorials/models/saaras)** | API, [₹0.49 per minute](https://sarvam.ai/pricing) | 22.3% | 17.9% | **Used.** Most accurate single model |
| **[kili](https://huggingface.co/shrirajh/parakeet-tamil-kili)** (NVIDIA Parakeet, trained further on Tamil) | Open | 24.7% | 21.0% | **Used.** Runs on a CPU, gives word times and can be trained further |
| [hima-asr](https://huggingface.co/Prahaladha/hima-asr) | Open | 24.1% | 23.0% | Not used. As a third model it changes WER only from 16.4% to 16.2%, and it needs PyTorch |
| [Gemini Transcribe 1](https://deepmind.google/models/model-cards/gemini-transcribe-1) | API | 22.7% | not run | Not used. No better than Sarvam, and the free tier does not allow personal data |
| [indic-transcribe-core](https://huggingface.co/bodhan-ai/indic-transcribe-core) and [flex](https://huggingface.co/bodhan-ai/indic-transcribe-flex) | Open, login needed | 27.5% and 29.2% | 32.7% and 33.3% on the 6 typed calls, kili 28.4% | Not used. Less accurate |
| [IndicConformer](https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual) | Open, login needed | 31.8% | not scored | Not used. Less accurate |
| [Gemini Helium](https://deepmind.google/models/model-cards/gemini-helium/) (general model) | API | 36.0% | not run | Not used. It got 14 clips in one request, so this score is unfair to it |
| [Whisper large-v2, trained on Tamil](https://huggingface.co/vasista22/whisper-tamil-large-v2) | Open | 40.8% | not scored | Not used. Less accurate |
| [Qwen3, trained on Tamil](https://huggingface.co/osmapi/tamil-asr-qwen3) | Open | 46.6% (184 clips) | not scored | Not used. Less accurate |
| [Whisper large-v3](https://huggingface.co/openai/whisper-large-v3) | Open | 53.3% | not scored | Not used. Less accurate |

kili's training data includes SPRING-INX, so its public score may be a bit too good. The public scores come from an earlier version of `words.py`. The final version changes the open models by 0.4 points at most. Sarvam and Gemini could not be scored again.

### Processing steps

The scores are the WER on the 17 normal calls, unless the row says something else.

| Option | What the test showed | Decision |
|---|---|---|
| Voice activity detection (Silero VAD) | Customers talk for 12 of the 43 minutes. The VAD keeps the other 31 minutes away from the models and makes Sarvam almost 3 times cheaper on this side | **Used** |
| Joining replies into long pieces | 155 of 386 replies are shorter than 1 second. With long pieces, Sarvam goes from 22.7% to 17.9% and kili from 26.7% to 21.0% | **Used** |
| Keeping the short pieces too | They fail in other places than the long ones. Three long readings give 17.6%, two long and one short give 16.4% | **Used** |
| Number of models | One gives 17.9%, two give 16.4%, three give 16.2%. Sarvam alone would have no flags | **Two** |
| kili's own score in place of comparing the readings | kili can say how sure it is of each word. With the same number of flags (364), the best of 4 versions of this score catches 123 of kili's 182 wrong words. Comparing the three readings catches 148. On the 6 typed calls, the strict test, both catch 13 of 30 | Not used |
| Noise reduction | The text got worse | Not used |
| Voice check that keeps only the customer | With kili on short pieces, the noisiest call improves from 155% to 94%. But the normal calls lose 98 of 268 real replies and get 2.4 points worse | Not used |
| A list of 50 loan and hospital words for Sarvam | One word better in 6 calls, slightly worse in the other 11 | Not used |
| A language model that picks between the readings | 1.3 points worse than the vote on the 6 typed calls, and 8 minutes for 282 replies | Not used |
| Training kili on these calls | 12 minutes of speech is too little, and calls used for training cannot prove the accuracy | Next step, see [`NOTE.md`](NOTE.md) |

These scores are from the experiments. The final program scores 16.9% and not 16.4%, because kili's text for some short pieces was different in the two runs. I have not found the reason yet.

### Building an in-house model

Of the models tested, kili is the best starting point for an in-house model. It is already close to Sarvam (21.0% against 17.9%), it can run on ViH's own servers, and it can be trained on ViH's calls. I found no way to train Sarvam's model through its API.

It needs data first. Published results with similar models show how much that matters:

| Model and training data | WER before | WER after |
|---|---|---|
| NVIDIA NeMo, 50 hours of Hindi call-centre calls ([paper](https://arxiv.org/abs/2606.18659)) | 44.4% | 23.3% |
| Whisper Medium, 100 hours of call-centre calls ([paper](https://arxiv.org/abs/2506.03681)) | 14.8% | 12.2% to 13.3%, depending on how the hours were picked |
| Whisper Base, 20 hours of earnings calls ([paper](https://arxiv.org/abs/2407.17874)) | 16.4% | 17.4%, so it got worse |

I would start with at least 50 hours of ViH calls with correct text, and test on calls that the model has never heard.

## Cost and vendor lock-in

### Three ways to run it

| Need | Mode | WER | Speed | Cost per call |
|---|---|---|---|---|
| Best text after the call | `python run.py calls/` | 16.9% | About 35 seconds per call on 2 CPU cores | About ₹1 |
| No data leaves the servers | `python run.py calls/ --free` | 21.0% | Almost 3 times faster than the audio, on 2 CPU cores | Free |
| Text during a live call (tested, not in this repository) | Sarvam alone, reply by reply | 22.7% | About 1.2 seconds per reply | About ₹1 |

### Which call uses the most

The program has no language model, so it uses **no tokens**. Sarvam charges by the minute of sound, and kili runs on your own CPU for free.

| Sent to Sarvam, all 19 calls | Minutes | Cost |
|---|---|---|
| The bot's side | 25.0 | ₹12.3 |
| The customer's side | 15.2 | ₹7.5 |
| **Total** | **40.2** | **₹19.7, about ₹1 per call** |

- **Most:** `call_3698c6957e02` with 4.5 minutes, ₹2.21. It is the longest call, and the people in the background are sent too.
- **Least:** `call_f30d19fc46f7` with 1.0 minute, ₹0.49.
- **Where to save:** the bot's side is 62% of the cost. With the bot's words from the system that runs it, a call costs about ₹0.40.
- **Tokens in the tests:** only the language model that picks between the readings used them, 56,129 in and 410,303 out for 282 replies. It is not in the program.

### Vendor lock-in

**Low.** Sarvam is the only outside service, and the program runs without it.

| If | Then |
|---|---|
| Sarvam stops, gets expensive or changes its model | `--free` works today with kili alone. WER goes from 16.9% to 21.0% |
| You want another speech model | Add one class in `stt.py` and change three lines in `run.py`. Tested with a dummy model |
| kili's page on Hugging Face disappears | Keep your own copy of the 2.4 GB model. Its licence (CC BY-SA 4.0) allows that |

The transcripts are plain `.txt` and `.json` files, so they do not depend on any vendor.

## Changing the code

| To change | Edit |
|---|---|
| When a sound counts as speech, and how long a pause ends a reply | `SPEECH` and `PAUSE` in `cut.py` |
| The length of the long pieces | `LONG` in `cut.py` |
| When a transcript gets the "DO NOT TRUST" warning | `TRUST` in `run.py` |
| Which spellings count as the same word | `SPELLINGS` in `words.py`, with a new case in `tests/test_words.py` |
| Who decides when all readings differ | `vote()` in `vote.py`. Now it is the last reading, Sarvam's |
| Add a speech model | A class in `stt.py` that takes sound and gives text. In `run.py`, import it, add its reading in `listen()` before Sarvam's, and add its name in `one_call()`. The vote takes any number of readings |

After a change, run `python -m pytest`. To see what the change did to the accuracy, transcribe the clips again with `run.py` and then run `python score.py`.

## What fails

- **Background speakers.** The VAD detects speech, not who is speaking, so the words of other people get into the transcript. Of the 2 failed calls, `call_3698c6957e02` gets the "DO NOT TRUST" warning and `call_83066804f95f` does not.
- **Names on the bot's side.** They have no flag, and many are wrong ([details](#names)).
- **All readings can be wrong together.** 5% of the words without a flag are still wrong.
- **One-channel recordings.** They work, but both voices are mixed in the text.
- **Live calls.** The program reads finished recordings. It does not stream.

## Data and licences

- **Keys** are read from `.env`, which is not in the repository. Neither is the audio.
- **Personal data.** The transcripts contain names, loan amounts and health details, so this repository should stay private.
- **Where the calls were processed:** Sarvam's API and a private Google Colab session. The Gemini models were tested only on public clips.
- **Sarvam's "Model training" setting was on when the calls were sent.** It lets Sarvam use the data to improve its models. Turn it off in Sarvam's settings before you send more calls.
- **AI assistance.** I used Claude for research, code and tests, and it has seen the text of the calls.
- **Third-party work:** [kili](https://github.com/shrirajh/parakeet-tamil-kili) (code Apache-2.0, weights CC BY-SA 4.0) and [Silero VAD](https://github.com/snakers4/silero-vad) (MIT). A trained version of kili has to keep the same licence if it is published.
