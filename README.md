# Tamil calls to text you can trust

This program turns a phone call between a bot and a Tamil customer into text. It writes both sides with times, and it marks every word it is not sure of.

```
[0:24] Customer: [monday clear ஆயிடும்]
[0:37] Customer: madam [monday] clear ஆயிடும்

Listen to these first (a number, a day or a yes/no differs):
[0:37] day: மண்டை | monday | monday
```

This is from one of the 20 clips. One of the 3 texts wrote மண்டை (head) for "Monday", so the word gets a mark.

## Results on the 20 clips

Wrong in 100 = wrong + missing + extra words for every 100 correct words, on the customer's side. Lower is better.

| | Calls | Words | kili alone | Sarvam alone | **This program** |
|---|---|---|---|---|---|
| Your "good calls" folder | 5 | 250 | 14.8 | 14.4 | **10.4** |
| Your "bad calls" folder | 12 | 770 | 23.0 | 19.1 | **19.0** |
| **All 17 normal calls** | 17 | 1,020 | 21.0 | 17.9 | **16.9** |
| The 2 noisy calls, also from "bad calls" | 2 | 245 | 100.0 | 89.8 | 92.2 |

- **The 20 clips are 19 different calls.** `call_fd7eca9cd28f` is there twice, so it is counted once.
- **The marks matter more than the score.** Words without a mark were right 95 in 100 times. Marked words were right 69 in 100 times. One STT alone cannot tell you which words to doubt.
- **Amounts, numbers and dates:** in the 17 normal calls, the customers said 63. 53 are right, 4 are wrong or missing but marked, and 6 are different or missing without a mark. I looked at those 6: 3 were said twice and written once, 1 has another ending, 1 is a missed "today", and 1 says "that day" where I typed "today". No wrong amount was left without a mark.
- **Only 6 calls are a strict test.** I typed those from zero, by ear. There this program has 18.3 and Sarvam alone 17.1. The other 11 I corrected on a page that already showed the STTs' text, so their score is a bit too kind.
- **The 2 noisy calls fail.** Other people talk in the background, and the program writes their words too.

All tables: [results/accuracy.md](results/accuracy.md). Transcripts: [transcripts/](transcripts/). Approach, failures and next steps on one page: [NOTE.md](NOTE.md).

## Set up

Python 3.10 or newer, about 3 GB of disk space and 4 GB of free memory. No graphics card needed.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env               # then put your Sarvam key in .env
```

## Run

```bash
python run.py calls/               # both STTs, writes transcripts/<call>.txt and .json
python run.py calls/ --free        # only kili: no key, and nothing leaves your computer
python score.py                    # compares transcripts/ with data/correct_text.csv
python -m pytest                   # tests, no key needed
```

- The first run downloads kili (2.4 GB). Every answer is saved in `cache/`, so a second run is quick and free.
- The customer must be on the left channel and the bot on the right, like in the 20 clips. If it is the other way, add `--customer right`.
- A file with one channel works, but both voices will be mixed in the text.

## How it works

```
call.wav -> cut.py -> stt.py -> vote.py -> run.py -> transcript
                                                 score.py -> accuracy
```

| File | Job |
|---|---|
| `cut.py` | Takes the two sides apart and finds where the customer talks (Silero VAD). Makes short pieces, one per reply, and long pieces, the replies joined up to 25 seconds. |
| `stt.py` | Sends the pieces to the 2 STTs. kili hears the short and the long pieces, Sarvam hears the long ones. That gives 3 texts. |
| `words.py` | Decides if two words are the same. `medical` = `மெடிக்கல்`, but 5,000 is never 6,000, and "paid" is never "will pay". |
| `vote.py` | Picks one text. 2 of 3 win. If all 3 differ, Sarvam's word is taken. |
| `run.py` | Runs everything for a folder and writes the transcripts. |
| `score.py` | Compares the transcripts with the typed text. |

## How to read a transcript

- **No mark:** all 3 texts have this word.
- **`[words in brackets]`:** the texts differ here, so listen before you use it.
- **The list at the end** shows the places where a number, a day or a yes/no differs, with what each text says. Check these first.
- **"DO NOT TRUST this transcript"** at the top: the 3 texts agree on fewer than 40 of 100 words.

## The STTs I tried

I tested 11. The public clips are 235 Tamil clips from the test part of SPRING-INX, 32 minutes, 92 calls. STTs that were clearly behind there were not scored on your calls. kili's training data includes SPRING-INX, so its public score may be a bit too kind. The public scores used an earlier version of `words.py`. The final version moves the free STTs by 0.4 at most. I could not re-score Sarvam and Gemini.

| STT | Price | Public clips, wrong in 100 | Your 17 normal calls | Decision |
|---|---|---|---|---|
| **Sarvam saaras:v4** | ₹0.49 a minute | 22.3 | 17.9 | **Used.** The best one alone |
| **kili** (NVIDIA's Parakeet, trained further on Tamil) | free, open | 24.7 | 21.0 | **Used.** Runs on a normal CPU, gives word times, and you can train it |
| hima-asr | free, open | 24.1 | 23.0 | Dropped. As a third STT it changes almost nothing (16.2 with it, 16.4 without it), and it needs PyTorch |
| Gemini Transcribe 1 | paid | 22.7 | not run | Dropped. No better than Sarvam, and its free tier does not allow personal data |
| indic-transcribe-core and flex | free, open | 27.5 and 29.2 | weaker on the 6 typed calls: 32.7 and 33.3, kili 28.4 | Dropped. It also needs a Hugging Face login |
| IndicConformer | free, open | 31.8 | not scored | Dropped. Weaker |
| Gemini Helium (a general model) | free key | 36.0 | not run | Dropped. I sent 14 clips in one request, so this score is unfair to it |
| Whisper large-v2, trained on Tamil | free, open | 40.8 | not scored | Dropped |
| Whisper large-v3 | free, open | 53.3 | not scored | Dropped |
| Qwen3, trained on Tamil | free, open | 46.6 (184 clips) | not scored | Dropped |

Where your calls went: Sarvam's API and a private Google Colab session. Claude, which I used to write and test the code, saw the texts. Nothing went to Gemini.

## Other options I tried

| Option | What happened | Decision |
|---|---|---|
| Silero VAD (finds where somebody talks) | The 19 calls are 43 minutes, the customer talks for 12. The VAD keeps 31 minutes of silence and noise away from the STTs, and makes Sarvam almost 3 times cheaper on this side. It cannot remove other people's voices, because that is speech too | **Used** |
| Longer pieces | 155 of the 386 replies are under 1 second, too short to guess a word. Joined up to 25 seconds, Sarvam goes from 22.7 to 17.9 and kili from 26.7 to 21.0 | **Used** |
| Short pieces too | They make other mistakes than long pieces. All 3 texts from long pieces: 17.6. With one text from short pieces: 16.4 | **Used** |
| 1, 2 or 3 STTs | 17.9, 16.4 and 16.2. One STT also cannot tell you which words to doubt | **2 STTs** |
| Cleaning the noise first | The text got worse | Dropped |
| Voice check: keep only the customer's voice | The noisiest call gets much better (155 to 94 wrong in 100, kili alone on short pieces). But in the normal calls it throws away 98 of 268 real replies, because most of them are too short to recognise a voice, and the score gets 2.4 worse. It also adds 0.3 seconds per piece | Dropped |
| A list of 50 loan and hospital words for Sarvam | One word better in 6 calls, slightly worse in the other 11 | Dropped |
| A language model picks between the texts | 1.3 worse than the vote on the 6 typed calls, and slow: 8 minutes for 282 replies | Dropped |
| Training kili on these calls | 12 minutes is too little, and calls used for training cannot prove the accuracy | Next step |

The scores in this table are from my tests on the 17 normal calls. The final program's own run gives 16.9 and not 16.4, because kili's texts for the short pieces came out a little different in the two runs.

## Accuracy or speed?

| You need | Use | Wrong in 100 | Speed | Cost per call |
|---|---|---|---|---|
| The best text, after the call | this program | 16.9 | about 35 seconds per call on 2 CPU cores | about ₹1 |
| Text during a live call | Sarvam alone, reply by reply | 22.7 | about 1.2 seconds per reply | about ₹1 |
| Free, and nothing leaves your servers | kili alone, long pieces | 21.0 | almost 3 times faster than the sound on 2 CPU cores | free |

## If you want your own STT: kili

- **It is open.** You can run it on your own servers, so no call leaves them. The weights are CC BY-SA 4.0: name the author, and share a trained version under the same licence if you publish it.
- **You can train it on your calls.** I found no way to do that with Sarvam's API.
- **It is already close.** Alone it makes 21.0 mistakes in 100 words, Sarvam 17.9.
- **It needs data first.** Others went from 44.4 to 23.3 with about 50 hours of Hindi calls ([paper](https://arxiv.org/abs/2606.18659)), and from 14.8 to about 12 to 13 with 100 hours of call-centre calls ([paper](https://arxiv.org/abs/2506.03681)). With 20 hours of earnings calls, Whisper got worse ([paper](https://arxiv.org/abs/2407.17874)). So I would start with 50 hours or more of your own calls with correct text, and test on calls it has never seen.

## Thanks to

[kili](https://github.com/shrirajh/parakeet-tamil-kili) (code Apache-2.0, weights CC BY-SA 4.0), [Silero VAD](https://github.com/snakers4/silero-vad) (MIT, the model file is in `models/`), and Sarvam's API. I used Claude to research, write and test the code.
