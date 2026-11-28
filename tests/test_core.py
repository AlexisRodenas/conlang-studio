import json
import random
import tempfile
import unittest
from pathlib import Path

from conlang_core import ConlangEngine, Lexeme, Orthography, Phonology, Project

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "sylvan.json"


class OrthographyTest(unittest.TestCase):
    def engine(self, rules):
        project = Project()
        project.orthography = Orthography(rules)
        return ConlangEngine(project)

    def test_without_rules_the_spelling_is_the_phonemes(self):
        self.assertEqual(self.engine({}).render("kata"), "kata")

    def test_digraphs_are_matched_before_single_letters(self):
        engine = self.engine({"t": "d", "th": "þ"})
        self.assertEqual(engine.render("thata"), "þada")

    def test_rules_are_applied_in_one_pass_not_chained(self):
        # With a=e and e=i, "a" must give "e" (not "i"), and "e" must give "i"
        engine = self.engine({"a": "e", "e": "i"})
        self.assertEqual(engine.render("ae"), "ei")


class GeneratorTest(unittest.TestCase):
    def test_words_only_use_the_language_sounds(self):
        project = Project()
        project.phonology = Phonology(["k", "t"], ["a"], ["CV"])
        engine = ConlangEngine(project, rng=random.Random(1))
        for _ in range(50):
            word = engine.gen_word(1, 3)
            self.assertRegex(word, r"^([kt]a){1,3}$")

    def test_generation_is_reproducible_with_a_seed(self):
        a = ConlangEngine(Project(), rng=random.Random(42))
        b = ConlangEngine(Project(), rng=random.Random(42))
        self.assertEqual([a.gen_word() for _ in range(10)], [b.gen_word() for _ in range(10)])

    def test_missing_vowels_gives_a_clear_error(self):
        project = Project()
        project.phonology = Phonology(["k"], [], ["CV"])
        with self.assertRaisesRegex(ValueError, "vowel"):
            ConlangEngine(project).gen_word()


class MorphologyAndSyntaxTest(unittest.TestCase):
    def test_suffix_hyphen_is_not_part_of_the_word(self):
        engine = ConlangEngine(Project())  # plural "-i", past "-ta"
        self.assertEqual(engine.inflect("kat", "noun", "pl"), "kati")
        self.assertEqual(engine.inflect("ram", "verb", "pst"), "ramta")
        self.assertEqual(engine.inflect("kat", "verb", "pl"), "kat")

    def test_word_order_is_followed(self):
        project = Project()
        roles = {'S': ('kai', 'pron', set()), 'V': ('vena', 'verb', set()), 'O': ('elin', 'noun', {'pl'})}
        for order, expected in [("SOV", "kai elini vena"), ("SVO", "kai vena elini"), ("VSO", "vena kai elini")]:
            project.syntax.basic_word_order = order
            self.assertEqual(ConlangEngine(project).linearize(roles), expected)

    def test_adjective_goes_at_the_end(self):
        roles = {'S': ('sael', 'noun', set()), 'V': ('lothi', 'verb', {'pst'}), 'Adj': ('shira', 'adj', set())}
        self.assertEqual(ConlangEngine(Project()).linearize(roles), "sael lothita shira")


class TranslatorTest(unittest.TestCase):
    def setUp(self):
        self.engine = ConlangEngine(Project.load(EXAMPLE))

    def test_french_to_conlang_keeps_punctuation_and_unknown_words(self):
        result = self.engine.translate_text("Je vois la forêt, Paul !", "fr", "con")
        self.assertEqual(result['output'], "kai vois a thaela, Paul!")
        self.assertIn("pron", result['pos'])

    def test_conlang_to_english(self):
        result = self.engine.translate_text("vena kai elin", "con", "en")
        self.assertEqual(result['output'], "see i star")

    def test_lookups(self):
        self.assertEqual([lx.form for lx in self.engine.lookup_by_gloss("STAR")], ["elin"])
        self.assertEqual([lx.fr for lx in self.engine.lookup_by_form("a")], ["la", "le"])


class ProjectFileTest(unittest.TestCase):
    def test_save_and_load_round_trip(self):
        project = Project.load(EXAMPLE)
        project.lexicon.append(Lexeme(form="ro", pos="noun", fr="pierre", en="stone"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lang.json"
            project.save(path)
            again = Project.load(path)
        self.assertEqual(again.to_dict(), project.to_dict())

    def test_unknown_keys_from_other_versions_are_ignored(self):
        data = json.loads(EXAMPLE.read_text(encoding='utf-8'))
        data["morphology"]["dual_suffix"] = "-ka"
        data["lexicon"].append({"form": "ul", "pos": "noun", "etymology": "?"})
        data["lexicon"].append({"pos": "noun"})  # no form: skipped
        project = Project.from_dict(data)
        self.assertEqual(project.morphology.noun_plural_suffix, "-ri")
        self.assertEqual(project.lexicon[-1].form, "ul")


if __name__ == '__main__':
    unittest.main()
