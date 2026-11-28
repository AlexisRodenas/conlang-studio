"""Conlang Studio core: data model and language engine, without any user interface.

Everything here is plain Python so it can be tested and reused outside the Tkinter app.
"""
import json
import random
import re
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

WORD_ORDERS = ('SOV', 'SVO', 'VSO', 'VOS', 'OSV', 'OVS')
PARTS_OF_SPEECH = ('noun', 'verb', 'adj', 'adv', 'det', 'pron', 'prep', 'num', 'conj')


# ——— Data model ———
@dataclass
class Morphology:
    noun_plural_suffix: str = "-i"
    verb_past_suffix: str = "-ta"


@dataclass
class Syntax:
    basic_word_order: str = "SOV"
    sentence_templates: list = field(default_factory=lambda: [
        "{S} {O} {V}",
        "{S} {V}",
        "{S} {V} {Adj}",
    ])


@dataclass
class Phonology:
    consonants: list = field(default_factory=lambda: list("ptkbdgmnsrfhlwy"))
    vowels: list = field(default_factory=lambda: list("aeiou"))
    syllable_patterns: list = field(default_factory=lambda: ["CV", "CVC", "VC"])


@dataclass
class Orthography:
    # phoneme -> grapheme; empty means the spelling is the phonemes themselves
    map: dict = field(default_factory=dict)


@dataclass
class Lexeme:
    form: str
    pos: str
    fr: str = ""
    en: str = ""
    notes: str = ""


def _known_fields(cls, data: dict) -> dict:
    """Keep only the keys the dataclass knows, so files from other versions still load."""
    names = {f.name for f in fields(cls)}
    return {k: v for k, v in (data or {}).items() if k in names}


@dataclass
class Project:
    name: str = "MyLanguage"
    phonology: Phonology = field(default_factory=Phonology)
    orthography: Orthography = field(default_factory=Orthography)
    morphology: Morphology = field(default_factory=Morphology)
    syntax: Syntax = field(default_factory=Syntax)
    lexicon: list = field(default_factory=list)  # list[Lexeme]

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "Project":
        p = Project()
        p.name = d.get("name", p.name)
        p.phonology = Phonology(**_known_fields(Phonology, d.get("phonology")))
        p.orthography = Orthography(**_known_fields(Orthography, d.get("orthography")))
        p.morphology = Morphology(**_known_fields(Morphology, d.get("morphology")))
        p.syntax = Syntax(**_known_fields(Syntax, d.get("syntax")))
        p.lexicon = [Lexeme(**_known_fields(Lexeme, x)) for x in d.get("lexicon", []) if x.get("form")]
        return p

    def save(self, path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2), encoding='utf-8')

    @staticmethod
    def load(path) -> "Project":
        return Project.from_dict(json.loads(Path(path).read_text(encoding='utf-8')))


# ——— Engine ———
class ConlangEngine:
    def __init__(self, project: Project, rng: random.Random = None):
        self.p = project
        self.rng = rng or random.Random()

    # Orthography (phoneme -> grapheme)
    def render(self, phon_seq: str) -> str:
        """Spell a phoneme sequence in one pass, longest phonemes first (for digraphs).

        One pass matters: with the rules a=e and e=i, "a" must give "e", not "i".
        """
        rules = self.p.orthography.map
        if not rules:
            return phon_seq
        keys = sorted((k for k in rules if k), key=len, reverse=True)
        pattern = re.compile('|'.join(re.escape(k) for k in keys))
        return pattern.sub(lambda m: rules[m.group(0)], phon_seq)

    def gen_syllable(self) -> str:
        ph = self.p.phonology
        if not ph.syllable_patterns:
            raise ValueError("Add at least one syllable pattern (e.g. CV).")
        pattern = self.rng.choice(ph.syllable_patterns)
        out = []
        for ch in pattern:
            if ch == 'C':
                if not ph.consonants:
                    raise ValueError("The pattern uses C but there is no consonant.")
                out.append(self.rng.choice(ph.consonants))
            elif ch == 'V':
                if not ph.vowels:
                    raise ValueError("The pattern uses V but there is no vowel.")
                out.append(self.rng.choice(ph.vowels))
            else:
                out.append(ch)
        return ''.join(out)

    def gen_word(self, min_syl: int = 1, max_syl: int = 3) -> str:
        min_syl = max(1, min_syl)
        max_syl = max(min_syl, max_syl)
        word = ''.join(self.gen_syllable() for _ in range(self.rng.randint(min_syl, max_syl)))
        return self.render(word)

    # Morphology
    def inflect(self, form: str, pos: str, feature: str) -> str:
        """Add a suffix. Suffixes are written with a leading hyphen ("-i"), which is not part of the word."""
        m = self.p.morphology
        if pos == 'noun' and feature == 'pl':
            return form + m.noun_plural_suffix.lstrip('-')
        if pos == 'verb' and feature == 'pst':
            return form + m.verb_past_suffix.lstrip('-')
        return form

    # Lexicon
    def lookup_by_gloss(self, token: str) -> list:
        """Find lexemes by French or English gloss (case-insensitive)."""
        t = token.lower()
        return [lx for lx in self.p.lexicon if t in (lx.fr.lower(), lx.en.lower())]

    def lookup_by_form(self, token: str) -> list:
        t = token.lower()
        return [lx for lx in self.p.lexicon if lx.form.lower() == t]

    def translate_tokens(self, tokens: list, src_lang: str, tgt: str = 'con') -> list:
        """Word-by-word translation through the lexicon.

        src_lang / tgt: 'fr', 'en' or 'con' (the constructed language).
        Returns (source token, translated token, part of speech); unknown words stay as they are.
        """
        out = []
        for tok in tokens:
            clean = re.sub(r"[^\w'-]", '', tok).lower()
            found = None
            if clean:
                for lx in self.p.lexicon:
                    if src_lang in ('fr', 'en') and tgt == 'con':
                        if (lx.fr if src_lang == 'fr' else lx.en).lower() == clean:
                            found = (tok, lx.form, lx.pos)
                    elif src_lang == 'con' and tgt in ('fr', 'en'):
                        if lx.form.lower() == clean:
                            gloss = lx.fr if tgt == 'fr' else lx.en
                            found = (tok, gloss or tok, lx.pos)
                    elif src_lang in ('fr', 'en') and tgt in ('fr', 'en'):
                        if (lx.fr if src_lang == 'fr' else lx.en).lower() == clean:
                            gloss = lx.fr if tgt == 'fr' else lx.en
                            found = (tok, gloss or tok, lx.pos)
                    if found:
                        break
            out.append(found or (tok, tok, ''))
        return out

    def translate_text(self, text: str, src_lang: str, tgt: str) -> dict:
        """Translate a sentence and return the output with an interlinear gloss."""
        tokens = re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
        mapped = self.translate_tokens(tokens, src_lang=src_lang, tgt=tgt)
        words = []
        for orig, form, _ in mapped:
            if re.fullmatch(r"[^\w\s]", orig) and words:
                words[-1] += orig  # punctuation sticks to the previous word
            else:
                words.append(form if not re.fullmatch(r"[^\w\s]", orig) else orig)
        return {
            'output': ' '.join(words),
            'source': ' '.join(m[0] for m in mapped),
            'pos': ' '.join(m[2] or '-' for m in mapped),
        }

    def linearize(self, roles: dict) -> str:
        """Build a sentence from roles, following the basic word order.

        roles: {'S': (form, pos, feats), 'V': ..., 'O': ..., 'Adj': ...} where feats is a set
        such as {'pl'} or {'pst'}. The adjective, if any, goes after its noun phrase at the end.
        """
        def inflected(role):
            form, pos, feats = roles[role]
            for feature in sorted(feats):
                form = self.inflect(form, pos, feature)
            return form

        seq = [inflected(symbol) for symbol in self.p.syntax.basic_word_order if roles.get(symbol)]
        if roles.get('Adj'):
            seq.append(inflected('Adj'))
        return ' '.join(seq)
