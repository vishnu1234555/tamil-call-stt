# Short note

## Approach

1. One STT can write a wrong amount that looks perfectly fine. So I use 3 texts of the same sound and compare them.
2. The two sides of the call are separate, so I cut only the customer's side, where the mistakes are.
3. kili (free, open) hears each reply alone and also joined into 25-second pieces. Sarvam (paid) hears the 25-second pieces.
4. 2 of 3 win. If all 3 differ, Sarvam's word is taken. Every place where they differ is marked, and numbers, days and yes/no are listed at the end of the transcript.
5. On the 17 normal calls this makes 16.9% mistakes, and Sarvam alone makes 17.9%. On the 6 calls I typed from zero, Sarvam alone is even a little better (17.1% against 18.3%). So the vote does not make the text much better. Its main use is the marks: words without a mark are right 95% of the time, marked words 69%. On the 6 typed calls, the strict test, it is 89% and 73%.

To see if the setup only fits these calls, I chose the best of 31 setups on 16 calls and scored it on the one it had not seen, for all 17 calls. The score got worse by only 0.5 points. So on new normal calls I expect about 13% to 21% mistakes.

## What failed

- **Other people in the background.** 2 of the 19 calls are not usable: 92.2% mistakes. The program says "do not trust" for one of them (`call_3698c6957e02`). The other one (`call_83066804f95f`) gets no warning.
- **I tested the STTs first and the length of the pieces last.** The length gave more than any change of STT.
- **kili's small file wrote nothing at all** on an older CPU, with no error message. The program uses the full file and stops if a whole call comes out empty.
- **My answer key is not perfect.** Only 6 calls are typed from zero. The other 11 were corrected on a page that already showed the STTs' text, which is kind to them.
- **Names on the bot's side.** Only Sarvam hears the bot, so there are no marks. The bot says the lender's name at the start of 16 calls, and 6 transcripts have it wrong. The name of the lender's app is wrong all 7 times. Customers say only 4 names in the 17 normal calls. 3 are right, and the wrong one is marked.
- **My score is a bit too kind.** It accepts small spelling differences. 9 of the 209 words it accepted this way are really a different word, like "I drink" for "I give". With those counted as mistakes, this program has 18.0% and Sarvam alone has 18.5%.
- **Not measured yet:** the rest of the bot's side, and how the accuracy changes with the dialect.

## What I would do next

1. Type the other 11 calls from zero, so that the whole score is a strict test.
2. Collect 50 hours or more of ViH calls with correct text and train kili on them. Test it on calls it has never seen.
3. Take the bot's words from the system that runs the bot, not from an STT. Then its names and amounts are exact, and a call costs less than half.
4. For the noise: use the voice check only on pieces over 1.5 seconds. There it lost just 3 of 105 real replies.
5. For live calls: send the customer's last replies together with the new one, so the STT still hears more than one word.
