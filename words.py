"""words.py: do two STT words mean the same word?

Numbers, days, paid / will pay / not paid, and I / we / they must match EXACTLY.
Every other word may differ a little in spelling, because each STT spells in its own way.
vote.py and score.py both use same(a, b) from here.

Number words and the table of English words in Tamil letters: github.com/shrirajh/parakeet-tamil-kili, kili/text (Apache-2.0).
"""
import re
import unicodedata
from functools import lru_cache

import pronouncing                                   # how English words sound (CMU dictionary)
from rapidfuzz.distance import Levenshtein           # how many letters differ
from kili.text.loanwords import latinize
from kili.text.numbers_ta import SPOKEN, cardinal, spoken_form


def words(text):
    """text -> list of words, in small letters, without dots, commas and [noise] tags. 5,000 stays one word."""
    text = re.sub(r"\[[^\]]*\]|₹|\bRs\.?", " ", unicodedata.normalize("NFC", text or ""))
    text = re.sub(r"(?<=\d),(?=\d)", "", text).lower()
    return re.sub(r"[^\w\s'\u0b80-\u0bff]", " ", text).split()


def show(word):
    """How a word looks in the transcript: English words in English letters. மெடிக்கல் -> medical, பேங்கில் -> bank-இல், emi -> EMI"""
    word = MORE.get(word) or latinize(word)
    return word.upper() if word in {"emi", "upi", "sms", "otp", "atm"} else word


# 1) numbers ----------------------------------------------------------------------------------------------
NUM = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
NUM |= {w: 10 * n for n, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
NUM |= {"hundred": 100, "thousand": 1000, "thousands": 1000, "lakh": 10**5, "lakhs": 10**5, "crore": 10**7, "crores": 10**7}
for n in list(range(100)) + [h * 100 for h in range(1, 10)] + [t * 1000 for t in range(1, 100)]:       # kili's Tamil number words
    NUM |= {w: n for w in (cardinal(n), spoken_form(cardinal(n))) if " " not in w}
NUM |= {w: NUM[written] for w, written in SPOKEN.items() if written in NUM}
for n, ws in {                                                                                            # spoken forms kili does not have
        100: "நூறு நூத்தி நூற்று", 200: "இருநூறு எரநூறு இரநூறு", 300: "முன்னூறு முந்நூறு", 400: "நானூறு நாநூறு", 500: "ஐநூறு ஐந்நூறு அஞ்ஞூறு அஞ்சுநூறு", 600: "அறநூறு அறுநூறு ஆறுநூறு",
        700: "எழுநூறு எழநூறு", 800: "எண்ணூறு எட்டுநூறு", 900: "தொள்ளாயிரம்", 1000: "ஆயிரம் ஆயிரத்து ஆயிரத்தி", 2000: "ரெண்டாயிரம் இரண்டாயிரம்", 3000: "மூவாயிரம் மூணாயிரம் மூன்றாயிரம்",
        4000: "நாலாயிரம் நான்காயிரம்", 5000: "ஐயாயிரம் அஞ்சாயிரம் ஐந்தாயிரம்", 6000: "ஆறாயிரம்", 7000: "ஏழாயிரம்", 8000: "எட்டாயிரம்", 9000: "ஒம்பதாயிரம் ஒன்பதாயிரம்", 15000: "பதினஞ்சாயிரம்",
        20000: "இருபதாயிரம் இருவதாயிரம்", 25000: "இருபத்தஞ்சாயிரம் இருவத்தஞ்சாயிரம்", 50000: "அம்பதாயிரம் ஐம்பதாயிரம்", 10**5: "லட்சம் இலட்சம் லட்சத்து லட்சத்தி லட்ச", 10**7: "கோடி"}.items():
    NUM |= dict.fromkeys(ws.split(), n)
for w, n in list(NUM.items()):
    if w.endswith("ு"): NUM.setdefault(w[:-1] + "ா", n)                                                   # பத்து -> பத்தாந்தேதி
    if w.endswith("ம்"):                                                                                   # ஆயிரம் -> ஆயிரத்துக்கு
        for e in ("த்து", "த்த", "த்தி", "ரூபா", "ருவா"): NUM.setdefault(w[:-2] + e, n)

MORE = {w: e for e, ws in {                                                                               # English words in Tamil letters that kili's table does not have
        "monday": "மண்டே மன்டே மண்டேய்", "tuesday": "டியூஸ்டே ட்யூஸ்டே", "wednesday": "வெட்னஸ்டே வென்ஸ்டே வெனஸ்டே", "thursday": "தர்ஸ்டே தேர்ஸ்டே", "friday": "ஃப்ரைடே பிரைடே ஃபிரைடே",
        "saturday": "சாட்டர்டே சட்டர்டே சாட்டர்டேய்", "sunday": "சண்டே சன்டே", "today": "டுடே", "tomorrow": "டுமாரோ டுமாரோவ் டுமாரா", "yesterday": "எஸ்டர்டே யெஸ்டர்டே",
        "january": "ஜனவரி", "february": "பிப்ரவரி பெப்ரவரி ஃபெப்ரவரி", "march": "மார்ச்", "april": "ஏப்ரல்", "june": "ஜூன்", "july": "ஜூலை", "august": "ஆகஸ்ட் ஆகஸ்ட்டு",
        "september": "செப்டம்பர்", "october": "அக்டோபர்", "november": "நவம்பர்", "december": "டிசம்பர்",
        "two": "டூ", "thirteen": "தர்ட்டீன் தேர்ட்டீன் தேர்ட்டின்", "fourteen": "ஃபோர்ட்டீன் ஃபார்ட்டீன்", "eighteen": "எய்ட்டீன் எயிட்டீன்", "nineteen": "நைன்டீன் நைன்ட்டீன்",
        "eighty": "எய்ட்டி எயிட்டி", "ninety": "நைன்டி நைன்ட்டி நைண்டி", "hundred": "ஹண்ட்ரட் ஹன்ட்ரட் ஹண்ட்ரெட்", "thousand": "தௌசண்ட் தௌசன்ட் தவுசண்ட் தவுசன்ட்",
        "lakh": "லேக் லாக்", "lakhs": "லேக்ஸ்", "crore": "க்ரோர் குரோர்"}.items() for w in ws.split()}
NUM |= {w: NUM[e] for w, e in MORE.items() if e in NUM}
AFTER_NUMBER = re.compile("(ரூபா|ரூபாய்|ரூவா|ருவா|வா|பா|ம்|வது|வதோ|ந்தேதி|ம்தேதி|தேதி|க்கு|க்கும்|க்குள்ள|க்குள்ளே|குள்ள|குள்ளே|ல|லேருந்து|லயிருந்து|உ|ஆ|ஏ|தான்|ங்க|ும்|ை|ன்னு|மணி|மணிக்கு)$")


@lru_cache(None)
def english(w):
    """சிக்ஸ்டீன் -> sixteen (only if a table knows this spelling)"""
    if w in MORE: return MORE[w]
    if not re.search("[\u0b80-\u0bff]", w): return w
    word, _, rest = latinize(w).lower().partition("-")
    return word if not re.match("[a-z]", rest) else w


@lru_cache(None)
def number(w):
    """ஐம்பதாயிரத்துக்கு -> 50000, ஃபார்ட்டி -> 40, 22 -> 22, ஆமா -> None"""
    if w.isdigit(): return int(w)
    if english(w) in NUM: return NUM[english(w)]
    for v in (w, w.replace("ன்ன", "ண்ண").replace("ஞ்சி", "ஞ்சு").replace("னைஞ்", "னஞ்")):                  # ஒன்னு = ஒண்ணு, அஞ்சி = அஞ்சு, பதினைஞ்சு = பதினஞ்சு
        for i in range(len(v), 2, -1):
            if v[:i] in NUM and (i == len(v) or AFTER_NUMBER.match(v[i:])): return NUM[v[:i]]
    for i in range(2, len(w) - 1):                                                                        # two number words together: twenty two, ஆறு ஆயிரம்
        x, y = (NUM.get(english(p)) if p in NUM or english(p) in NUM else None for p in (w[:i], w[i:]))
        if x and y in (100, 1000, 10**5, 10**7): return x * y
        if x in range(20, 100, 10) and y in range(1, 10): return x + y


# 2) days and months --------------------------------------------------------------------------------------
DAYS = set("monday tuesday wednesday thursday friday saturday sunday january february march april may june july august september october november december today tomorrow yesterday".split())
TAMIL_DAY = {w: d for d, ws in {
        "today": "இன்னைக்கு இன்னைக்கி இன்னிக்கு இன்றைக்கு இன்னக்கு இன்னக்கி", "tomorrow": "நாளைக்கு நாளைக்கி நாளை", "day after": "நாளன்னைக்கு", "yesterday": "நேத்து நேற்று நேத்திக்கு",
        "monday": "திங்கள்", "tuesday": "செவ்வாய்", "wednesday": "புதன்", "thursday": "வியாழன்", "friday": "வெள்ளி", "saturday": "சனி", "sunday": "ஞாயிறு"}.items() for w in ws.split()}

def day(w):
    """நாளைக்கு -> tomorrow, மண்டே -> monday, ஆமா -> None"""
    w = re.sub("(?<=க்கு)ம்$", "", w)                                                                      # நாளைக்கும் = நாளைக்கு
    return TAMIL_DAY.get(w) or (english(w) if english(w) in DAYS else None)


# 3) paid / will pay / not paid, and who ------------------------------------------------------------------
NOT = re.compile("மாட்[டற]|முடிய(ல|ாது)|வேண்டாம்|வேணாம்|^இல்ல|(?<=[க-ஹ])(ல|லை|லைங்க|லிங்க|லேன்)$|(ாது|ாதுங்க|ாதீங்க)$")
WILL = re.compile("(ற|வ|ப்ப)(ேன்|ோம்|ாங்க|ேங்க|ான்|ாள்|ார்|ீங்க|ோங்க)(ங்க)?$|(ுது|ுதுங்க|ும்|ும்ங்க)$")
DONE = re.compile("(ட்ட|ின|ுன|ன்ன|ச்ச|ந்த|த்த|ஞ்ச)(ேன்|ோம்|ாங்க|ேங்க|ான்|ாள்|ார்|ீங்க|ோங்க)(ங்க)?$|(ச்சு|ட்டுச்சு|டுச்சு|டிச்சு)$")
WHO = {"ேன்": "I", "ேங்க": "I", "ோம்": "we", "ாங்க": "they", "ான்": "he", "ாள்": "she"}

YES = set("yes yeah ok okay ஓகே ஆமா ஆமாம் ஆமாங்க ஆமாங்கய்யா சரி சரிங்க சரிம்மா".split())

def tense(w):
    """கட்டிட்டேன் -> done, கட்டிடுவேன் -> will, கட்டல -> not, ஆமா -> yes"""
    return "yes" if w in YES else "not" if NOT.search(w) else "will" if WILL.search(w) else "done" if DONE.search(w) else None

def who(w): return next((p for ending, p in WHO.items() if w.endswith(ending)), None)

def exact_ok(a, b):
    """False when a and b are different numbers, different days, or a different paid / will pay / not paid"""
    if number(a) != number(b) or day(a) != day(b): return False
    return not (tense(a) and tense(b) and tense(a) != tense(b))


# 4) the same English word with another Tamil ending ------------------------------------------------------
OWN_WORD = {"பத்தி", "உங்க", "எல்லாம்", "கிட்ட", "கிட்டே", "தான்", "தானே"}                                   # endings that are also words of their own

@lru_cache(None)
def english_and_ending(w):
    """bankல -> (bank, ல), பேங்கில் -> (bank, இல்), family -> (family, ""), ஆமா -> (None, "")"""
    if w in MORE: return MORE[w], ""
    m = re.fullmatch("([a-z']+)(?:-([\u0b80-\u0bff]+))?", latinize(w).lower())                            # latinize cuts only endings on kili's list
    return (m.group(1), m.group(2) or "") if m else (None, "")

def same_english(a, b):
    """family = ஃபேமிலிக்கு, bankல = பேங்கில்"""
    (x, end_x), (y, end_y) = english_and_ending(a), english_and_ending(b)
    if not x or not y or (end_x != end_y and {end_x, end_y} & OWN_WORD): return False
    return x == y or (len(x) > 3 and x.rstrip("s") == y.rstrip("s"))


# 5) sound, for all other words ---------------------------------------------------------------------------
# One rough sound per letter. Letters that STTs mix up (ன ண ந, ல ள ழ, ர ற, short and long vowels) get the same sound.
LETTER = dict(zip("கஙசஞடணதநபமயரலவழளறனஜஷஸஶ", "knsntntnpmyrlvllrnssss")) | {"ஹ": ""}
VOWEL = dict(zip("அஆஇஈஉஊஎஏஐஒஓஔ", "aaiiuueeaooo"))
SIGN = dict(zip("ாிீுூெேைொோௌ", "aiiuueeaooo"))
ENGLISH_SOUND = dict(p.split("=") for p in ("AA=a AE=a AH=a AO=o AW=a AY=a EH=e ER=ar EY=e IH=i IY=i OW=o OY=a UH=u UW=u B=p CH=s D=t DH=t F=p G=k HH= JH=s K=k L=l M=m N=n NG=n P=p R=r "
                                            "S=s SH=s T=t TH=t V=v W=v Y=y Z=s ZH=s").split(" "))
SPELLINGS = [{"emi", "இஎம்ஐ"}, {"ok", "okay", "ஓகே"}, {"mam", "ma'am", "maam", "madam"}, {"ம்", "உம்", "ம்ம்", "உம்ம்", "ஹம்"}]      # same word, very different letters

def tamil_sound(w):
    out = ""
    for ch, after in zip(w, w[1:] + " "):
        if ch in LETTER: out += LETTER[ch] + ("" if after == "்" else SIGN.get(after, "a"))
        elif ch in VOWEL: out += VOWEL[ch]
    return out

def english_sound(w):
    known = pronouncing.phones_for_word(w)
    if known: return "".join(ENGLISH_SOUND[re.sub(r"\d", "", p)] for p in known[0].split())
    return re.sub("[hwq]", "", w).translate(str.maketrans("cbdgfjz", "kptkpss"))

@lru_cache(None)
def sound(w):
    """family -> pamali, ஃபேமிலி -> pemili. The letter ஃ makes no sound of its own."""
    parts = re.findall(r"[a-z']+|[\u0b80-\u0bff]+", w.replace("ஃ", ""))
    code = "".join(english_sound(p) if p[0] <= "z" else tamil_sound(p) for p in parts) or w
    return re.sub(r"(.)\1+", r"\1", code)                                                                 # ட்ட = ட

def sounds_same(a, b):
    (x, _), (y, _) = english_and_ending(a), english_and_ending(b)
    if any({a, b} <= s or {x, y} <= s for s in SPELLINGS): return True
    if x and y: return False                                                                              # we know both English words and they differ: madam is not மாடல் (model)
    eng_a, eng_b = (re.fullmatch("[a-z']+", w) is not None for w in (a, b))
    x, y = sound(a), sound(b)
    if x == y: return True
    vowels = x[:1] in "aeiou" and y[:1] in "aeiou"
    if x[:1] != y[:1] and not (vowels and eng_a != eng_b): return False                                  # the first sound must be the same
    longer, wrong = max(len(x), len(y)), Levenshtein.distance(x, y)
    if eng_a != eng_b: return longer >= 4 and wrong / longer <= 0.34                                     # an English word and its Tamil spelling
    return (longer >= 4 and wrong <= 1) or (longer >= 9 and wrong <= 2)                                  # two Tamil words: only a small change


@lru_cache(None)
def same(a, b):
    """The one question vote.py and score.py ask: is this the same word?"""
    if a == b or {a, b} == {"to", "டூ"}: return True                                                     # "to" and "two" are both written டூ
    if not exact_ok(a, b): return False                                                                  # 5,000 / 6,000, paid / will pay
    if number(a) is not None or day(a) is not None: return True                                          # ஐயாயிரம் = 5000
    if who(a) and who(b) and who(a) != who(b): return False                                              # I will pay / we will pay
    return same_english(a, b) or sounds_same(a, b)
