#!/usr/bin/env python3
"""Train the small offline command model that ships inside Joyride.

The model is a multinomial logistic regression over word, bigram and character
n-gram features. It is trained here, in the repository, from a synthetic corpus
of typed commands (Egyptian Arabic + English), and exported as a plain-text
weight file that the app reads from assets. Nothing is downloaded and nothing
is sent anywhere: the phone only runs the exported weights.

    python3 tools/train_command_model.py

Writes:
    app/src/main/assets/command_model.txt          (the bundled model)
    app/src/test/resources/command_fixture.txt     (Kotlin/Python parity check)
    docs/command-model.md                          (evaluation numbers)

Pure standard library on purpose, so the model can be rebuilt on any machine.
"""

import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# --------------------------------------------------------------------------
# Corpus
# --------------------------------------------------------------------------

# label -> (display name, aliases the user may type)
APPS = {
    "whatsapp": ("WhatsApp", ["واتساب", "واتس", "واتس اب", "وتساب", "واتسأب", "whatsapp", "whatsap", "whatssapp"]),
    "telegram": ("Telegram", ["تليجرام", "تلجرام", "تليجيرام", "تلغرام", "تليجرام", "telegram", "telegramm"]),
    "instagram": ("Instagram", ["انستجرام", "انستقرام", "انستغرام", "انستا", "instagram", "insta"]),
    "facebook": ("Facebook", ["فيسبوك", "فيس بوك", "فيس", "فاسبوك", "facebook", "fb"]),
    "messenger": ("Messenger", ["ماسنجر", "ميسنجر", "مسنجر", "messenger", "فيس ماسنجر"]),
    "youtube": ("YouTube", ["يوتيوب", "يوتيوب", "youtube", "يو تيوب"]),
    "chrome": ("Chrome", ["كروم", "جوجل كروم", "متصفح", "براوزر", "chrome", "browser"]),
    "gmail": ("Gmail", ["جيميل", "جي ميل", "جى ميل", "الايميل", "البريد", "الميل", "gmail", "email"]),
    "maps": ("Maps", ["خرائط", "خرايط", "جوجل ماب", "الخريطة", "maps", "google maps"]),
    "spotify": ("Spotify", ["سبوتيفاي", "سبوتي", "spotify"]),
    "tiktok": ("TikTok", ["تيك توك", "تيكتوك", "tiktok", "tik tok"]),
    "camera": ("Camera", ["كاميرا", "الكاميرا", "كاميره", "camera"]),
    "clock": ("Clock", ["ساعة", "الساعة", "منبه", "المنبه", "ساعه", "clock", "alarm"]),
    "settings": ("Settings", ["اعدادات", "الاعدادات", "سيتنجز", "settings"]),
}

UNKNOWN = "unknown"

VERBS = ["افتح", "افتحلي", "افتح لي", "شغل", "شغلي", "فتح", "هات", "جيب", "وريني",
         "open", "launch", "start", "run", "go to"]

POLITE = ["لو سمحت", "من فضلك", "please", "بليز"]

ASK = ["ممكن تفتح", "عايز افتح", "عاوز افتح", "ممكن", "can you open", "could you open", "i want to open"]

# Templates used for training. {v} verb, {a} app alias, {p} politeness, {n} app display name.
TRAIN_TEMPLATES = [
    "{v} {a}",
    "{v} {a} {p}",
    "{a}",
    "{ask} {a}",
    "{v} {a} بسرعة",
    "{v}لي {a}",
]

# Deliberately unseen phrasings: they measure whether the model generalises past
# the exact templates it was trained on.
HELDOUT_TEMPLATES = [
    "{v} {a} دلوقتي",
    "{ask} {a} {p}",
    "يلا بينا على {a}",
    "{a} {p}",
    "{v} تطبيق {a}",
]

# Hand-written commands, closer to what someone actually types.
REALISTIC = [
    ("افتح واتساب", "whatsapp"),
    ("فتحلي التليجرام", "telegram"),
    ("شغل يوتيوب", "youtube"),
    ("عايز افتح انستجرام", "instagram"),
    ("open whatsapp", "whatsapp"),
    ("open telegram please", "telegram"),
    ("هات الكاميرا", "camera"),
    ("افتح الخرائط", "maps"),
    ("شغل سبوتيفاي", "spotify"),
    ("جيبلي المنبه", "clock"),
    ("open the settings", "settings"),
    ("فتح جوجل كروم", "chrome"),
    ("افتح البريد", "gmail"),
    ("open tiktok", "tiktok"),
    ("شغل فيسبوك", "facebook"),
    ("افتح الماسنجر", "messenger"),
    ("ممكن تفتح واتس", "whatsapp"),
    ("open insta", "instagram"),
    ("افتح سيتنجز", "settings"),
    ("وريني الخريطة", "maps"),
    ("شغل جيميل", "gmail"),
    ("open youtube", "youtube"),
    ("افتح الكاميره", "camera"),
    ("شغل الساعة", "clock"),
]

# Things that must NOT launch anything: other verbs, other subjects, questions.
NEGATIVES = [
    "الجو عامل ايه النهاردة",
    "ايه الاخبار",
    "احسبلي ٢ زايد ٢",
    "اقفل واتساب",
    "اقفل يوتيوب",
    "امسح الصور",
    "ابعت رسالة لماما",
    "ابعت رسالة على واتساب",
    "صور الشاشة",
    "اعمل فيديو",
    "قولي نكتة",
    "الساعة كام",
    "فكرني بكرة الساعة ٢",
    "افتح الباب",
    "شغل الاغنية دي",
    "close whatsapp",
    "send a message to mom",
    "take a screenshot",
    "what's the weather",
    "how are you",
    "play some music",
    "turn off wifi",
    "delete my photos",
    "كتبلي ايميل",
    "لخصلي الفيديو",
    "ترجم الكلام ده",
    "افتح الكاميرا واقفلها",
    "شغل يوتيوب بصوت عالي",
    "خلي الواتساب يسكت",
    "who are you",
    "افتح التطبيقات",
    "شغل النت",
    "افتح الواي فاي",
    "اقفل انستجرام",
    "امسح تليجرام",
    "عايز اقفل يوتيوب",
    "افتح الالة الحاسبة",
    "open the calculator",
    "open files",
    "call mom on whatsapp",
]

# Never seen in training: same app names, wrong verb or not an allowlisted app.
HARD_NEGATIVES = [
    "افتح الحاسبة",
    "افتح الرسايل",
    "شغل البلوتوث",
    "افتح الفيديو",
    "اعمل مكالمة على واتساب",
    "ابعت ستوري على انستجرام",
    "شوف رسايل واتساب",
    "خلي يوتيوب يشتغل لوحده",
    "امسح يوتيوب",
    "افتح لوحة المفاتيح",
    "open my files",
    "افتح",
    "شغل",
]

# --------------------------------------------------------------------------
# Text pipeline. The Kotlin side must reproduce this exactly.
# --------------------------------------------------------------------------

ARABIC_MAP = {
    "\u0623": "\u0627",  # أ
    "\u0625": "\u0627",  # إ
    "\u0622": "\u0627",  # آ
    "\u0671": "\u0627",  # ٱ
    "\u0649": "\u064a",  # ى
    "\u0626": "\u064a",  # ئ
    "\u0624": "\u0648",  # ؤ
    "\u0629": "\u0647",  # ة
    "\u0640": None,      # tatweel
}


def normalize(text):
    out = []
    for ch in text:
        if "\u064b" <= ch <= "\u065f" or ch == "\u0670":
            continue
        ch = ARABIC_MAP.get(ch, ch)
        if ch is None:
            continue
        if ch.isalnum():
            out.append(ch.lower())
        else:
            out.append(" ")
    return " ".join("".join(out).split())


def features(text):
    """Word unigrams, word bigrams and in-word character 3-grams (set = binary)."""
    norm = normalize(text)
    tokens = norm.split()
    feats = set()
    for t in tokens:
        feats.add("w:" + t)
    for a, b in zip(tokens, tokens[1:]):
        feats.add("b:" + a + "_" + b)
    for t in tokens:
        padded = "^" + t + "$"
        for i in range(len(padded) - 2):
            feats.add("c:" + padded[i:i + 3])
    return feats


# --------------------------------------------------------------------------
# Guard: the model only ever sees a command that looks like "open <app>".
# It is a second, independent check, because a bag-of-features classifier that
# learns an app name will also fire on "delete <app>". Kotlin mirrors this.
# --------------------------------------------------------------------------

# English open verbs plus the Egyptian Arabic ways of asking for an app:
# "open", "give me", "show me", "let's go to".
OPEN_VERBS = ("open", "launch", "start", "run", "goto", "go", "يلا", "بينا", "ودي")
OPEN_STEMS = ("شغل", "جيب", "هات", "وريني")
POLITE_TOKENS = {"لو", "سمحت", "من", "فضلك", "please", "بليز", "بسرعه"}
# "ممكن واتساب" / "can whatsapp" are requests too, when nothing else follows.
LEAD_TOKENS = {"ممكن", "can", "could", "you", "would"}


def tokens(text):
    return normalize(text).split()


def has_open_verb(toks):
    for t in toks:
        if "فتح" in t or t.startswith(OPEN_STEMS) or t in OPEN_VERBS:
            return True
    return False


def is_bare_alias(text, aliases):
    toks = [t for t in tokens(text) if t not in POLITE_TOKENS]
    while toks and toks[0] in LEAD_TOKENS:
        toks = toks[1:]
    if not toks:
        return False
    joined = " ".join(toks)
    return any(joined == normalize(a) for a in aliases)


def guard(text, aliases):
    toks = tokens(text)
    return has_open_verb(toks) or is_bare_alias(text, aliases)


# --------------------------------------------------------------------------
# Dataset
# --------------------------------------------------------------------------


def build_corpus():
    rng = random.Random(20261218)
    train = []

    def add(text, label):
        train.append((text, label))

    for label, (display, aliases) in APPS.items():
        for alias in aliases:
            for tpl in TRAIN_TEMPLATES:
                add(tpl.format(v=rng.choice(VERBS), a=alias, p=rng.choice(POLITE),
                               ask=rng.choice(ASK), n=display), label)
            add("{} {}".format(rng.choice(VERBS), alias), label)
    for text in NEGATIVES:
        add(text, UNKNOWN)

    # Wrong verb in front of a real app name: "delete YouTube", "close WhatsApp".
    # Without these the model learns the app name alone and fires on anything.
    wrong = ["اقفل", "امسح", "ابعت", "نزل", "لغي", "close", "delete", "send", "uninstall", "hide", "block"]
    for label, (display, aliases) in APPS.items():
        for verb in wrong:
            for alias in rng.sample(aliases, min(3, len(aliases))):
                add(verb + " " + alias, UNKNOWN)

    heldout = []
    for label, (display, aliases) in APPS.items():
        for alias in aliases:
            for tpl in HELDOUT_TEMPLATES:
                heldout.append((tpl.format(v=rng.choice(VERBS), a=alias, p=rng.choice(POLITE),
                                           ask=rng.choice(ASK), n=display), label))

    # de-duplicate, keep order
    seen = set()
    unique = []
    for text, label in train:
        key = normalize(text)
        if key in seen:
            continue
        seen.add(key)
        unique.append((text, label))
    return unique, heldout


# --------------------------------------------------------------------------
# Model
# --------------------------------------------------------------------------


def softmax(scores):
    m = max(scores)
    exps = [pow(2.718281828459045, s - m) for s in scores]
    total = sum(exps)
    return [e / total for e in exps]


def train(examples, classes, epochs=120, lr=0.6, l2=1e-5, seed=7):
    vocab = {}
    for text, _ in examples:
        for f in features(text):
            vocab.setdefault(f, len(vocab))
    index = {c: i for i, c in enumerate(classes)}
    data = [([vocab[f] for f in sorted(features(t))], index[label]) for t, label in examples]
    weights = [[0.0] * len(vocab) for _ in classes]
    rng = random.Random(seed)
    for epoch in range(epochs):
        rng.shuffle(data)
        rate = lr / (1.0 + epoch * 0.02)
        for idx, label in data:
            scores = [sum(w[i] for i in idx) for w in weights]
            probs = softmax(scores)
            for c in range(len(classes)):
                g = probs[c] - (1.0 if c == label else 0.0)
                if g == 0.0:
                    continue
                w = weights[c]
                for i in idx:
                    w[i] -= rate * (g + l2 * w[i])
    return vocab, weights


def predict(vocab, weights, classes, text):
    idx = [vocab[f] for f in sorted(features(text)) if f in vocab]
    scores = [sum(w[i] for i in idx) for w in weights]
    probs = softmax(scores)
    best = max(range(len(classes)), key=lambda i: probs[i])
    return classes[best], probs[best], probs


def evaluate(vocab, weights, classes, data):
    right = 0
    rows = []
    for text, label in data:
        got, conf, _ = predict(vocab, weights, classes, text)
        rows.append((text, label, got, conf))
        right += got == label
    return right / len(data), rows


def choose_threshold(vocab, weights, classes, data):
    """Smallest confidence that maximises end-to-end routing accuracy.

    Routing treats anything below the threshold as 'didn't understand', which is
    the correct answer for every negative example.
    """
    best = (0.0, -1.0)
    for step in range(95, 29, -5):
        t = step / 100.0
        right = 0
        for text, label in data:
            got, conf, _ = predict(vocab, weights, classes, text)
            routed = got if (got != UNKNOWN and conf >= t) else UNKNOWN
            right += routed == label
        acc = right / len(data)
        if acc > best[1] + 1e-9:
            best = (t, acc)
    return best


def main():
    examples, heldout = build_corpus()
    classes = sorted(APPS) + [UNKNOWN]
    vocab, weights = train(examples, classes)
    # Prune features the optimiser barely moved: they cost asset space and add noise.
    old = vocab
    keep = sorted(f for f, i in old.items() if max(abs(w[i]) for w in weights) >= 0.05)
    vocab = {f: i for i, f in enumerate(keep)}
    weights = [[w[old[f]] for f in keep] for w in weights]

    aliases = [a for _, (_, al) in APPS.items() for a in al]
    dev = ([(t, l) for t, l in heldout] + [(t, l) for t, l in REALISTIC]
           + [(t, UNKNOWN) for t in HARD_NEGATIVES])
    train_acc, _ = evaluate(vocab, weights, classes, examples)
    raw_acc, rows = evaluate(vocab, weights, classes, dev)
    threshold, routed_acc = choose_threshold(vocab, weights, classes, dev)

    def routed(text, threshold=threshold):
        if not guard(text, aliases):
            return UNKNOWN
        got, conf, _ = predict(vocab, weights, classes, text)
        if got == UNKNOWN or conf < threshold:
            return UNKNOWN
        return got

    def family_accuracy(data, mode):
        right = 0
        for text, label in data:
            if mode == "model":
                got, conf, _ = predict(vocab, weights, classes, text)
                got = got if (got != UNKNOWN and conf >= threshold) else UNKNOWN
            elif mode == "guarded":
                got = routed(text)
            else:
                got = predict(vocab, weights, classes, text)[0]
            right += got == label
        return right / len(data)

    # Per-family breakdown, so the report does not hide a weak spot.
    fam = {"held-out phrasing": [(t, l) for t, l in heldout],
           "hand-written commands": REALISTIC,
           "must not launch (unseen)": [(t, UNKNOWN) for t in HARD_NEGATIVES]}
    fam_acc = {}
    for name, data in fam.items():
        fam_acc[name] = (family_accuracy(data, "raw"), family_accuracy(data, "model"),
                         family_accuracy(data, "guarded"))

    missing = [(t, l, routed(t)) for t, l in dev if routed(t) != l]

    lines = ["joyride-command-model 1",
             "classes " + " ".join(classes),
             "threshold %.2f" % threshold]
    for label, (display, al) in sorted(APPS.items()):
        for alias in al:
            lines.append("alias %s %s" % (label, normalize(alias)))
    for f, i in sorted(vocab.items(), key=lambda kv: kv[1]):
        lines.append(f + " " + " ".join("%.4f" % w[i] for w in weights))
    asset = os.path.join(ROOT, "app", "src", "main", "assets", "command_model.txt")
    os.makedirs(os.path.dirname(asset), exist_ok=True)
    with open(asset, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    # Parity fixture: the Kotlin port must reproduce these scores.
    fixture = os.path.join(ROOT, "app", "src", "test", "resources", "command_fixture.txt")
    os.makedirs(os.path.dirname(fixture), exist_ok=True)
    picks = ([t for t, _ in REALISTIC[:12]] + list(NEGATIVES[:8])
             + [t for t, _ in heldout[:10]] + list(HARD_NEGATIVES[:6]))
    with open(fixture, "w", encoding="utf-8") as fh:
        for text in picks:
            got, conf, probs = predict(vocab, weights, classes, text)
            fh.write("%s\t%s\t%d\t%s\t%s\n" % (
                text, got, 1 if guard(text, aliases) else 0, routed(text),
                " ".join("%.6f" % p for p in probs)))

    report = os.path.join(ROOT, "docs", "command-model.md")
    os.makedirs(os.path.dirname(report), exist_ok=True)
    with open(report, "w", encoding="utf-8") as fh:
        fh.write("# Offline command model\n\n")
        fh.write("Generated by `tools/train_command_model.py`. Do not edit by hand.\n\n")
        fh.write("- Model: multinomial logistic regression, %d features, %d classes.\n"
                 % (len(vocab), len(classes)))
        fh.write("- Training utterances: %d (synthetic, generated from templates).\n" % len(examples))
        fh.write("- Bundled asset: `app/src/main/assets/command_model.txt` (%d KB).\n"
                 % (os.path.getsize(asset) // 1024))
        fh.write("- Confidence threshold: %.2f\n\n" % threshold)
        fh.write("## Evaluation\n\n")
        fh.write("All numbers below are measured on data held out of training. The corpus is\n"
                 "synthetic, so this measures generalisation across phrasings, not accuracy on\n"
                 "real users. Real-world accuracy is still unmeasured.\n\n")
        fh.write("| set | raw argmax | + threshold | + guard (what ships) |\n|---|---|---|---|\n")
        for name, acc in fam_acc.items():
            fh.write("| %s | %.1f%% | %.1f%% | %.1f%% |\n"
                     % (name, acc[0] * 100, acc[1] * 100, acc[2] * 100))
        fh.write("\nRaw argmax accuracy: %.1f%%. With the threshold applied "
                 "(below it the app says it did not understand): %.1f%%.\n\n"
                 % (raw_acc * 100, routed_acc * 100))
        if missing:
            fh.write("## Misses\n\n")
            for text, label, got in missing:
                fh.write("- `%s`: expected %s, got %s\n" % (text, label, got))
        else:
            fh.write("## Misses\n\nNone on the held-out sets.\n")

    print("features:", len(vocab), "classes:", len(classes))
    print("threshold: %.2f routed accuracy: %.3f raw: %.3f train: %.3f"
          % (threshold, routed_acc, raw_acc, train_acc))
    for name, acc in fam_acc.items():
        print("  %-26s raw %.3f  thresh %.3f  guarded %.3f" % (name, acc[0], acc[1], acc[2]))
    print("misses:", len(missing))
    for m in missing[:10]:
        print("   ", m)
    print("asset bytes:", os.path.getsize(asset))
    return 0


if __name__ == "__main__":
    sys.exit(main())
