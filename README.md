# Conlang Studio

[![Tests](https://github.com/AlexisRodenas/conlang-studio/actions/workflows/tests.yml/badge.svg)](https://github.com/AlexisRodenas/conlang-studio/actions/workflows/tests.yml)

**Desktop tool to build constructed languages · Outil pour créer des langues inventées**

![Translator](docs/trans.png)

🇬🇧 [English](#english) · 🇫🇷 [Français](#français)

---

## English

Conlang Studio helps worldbuilders and game masters design a language for their setting: its sounds, its spelling, its vocabulary and a few grammar rules, then translate simple sentences word by word. Written in Python with Tkinter, with no dependency outside the standard library.

### Features

- **Phonology & orthography**: consonants, vowels, syllable patterns (`CV`, `CVC`…), and spelling rules (`θ=th`, `ʃ=sh`). Spelling is applied in a single pass, longest phonemes first, so digraphs work and rules never chain.
- **Word generator**: random words that follow the language's sounds and syllables; add the ones you like to the lexicon.
- **Lexicon**: words with part of speech, French and English glosses and notes; CSV export.
- **Morphology & syntax**: plural and past suffixes, basic word order (SOV, SVO, VSO…), sentence composer.
- **Translator**: French / English ↔ constructed language through the lexicon, with an interlinear gloss.
- Projects saved as readable JSON. An example language, *Sylvan*, is in `examples/`.

![Lexicon](docs/lex.png)

### Run it

Python 3.10 or newer (Tkinter is included with the official Windows and macOS installers).

```bash
python conlang_studio.py                         # empty project
python conlang_studio.py examples/sylvan.json    # open the example
```

### Tests

```bash
python -m unittest discover tests
```

### Code layout

| File | Content |
| --- | --- |
| `conlang_core.py` | Data model (dataclasses), word generator, spelling, morphology, word order, translator. No UI, fully tested. |
| `conlang_studio.py` | Tkinter interface (tabs, dialogs, files) |
| `tests/test_core.py` | Unit tests (`unittest`) |
| `examples/sylvan.json` | Example language |

---

## Français

Conlang Studio aide les créateurs d'univers et les MJ à concevoir une langue pour leur monde : ses sons, son écriture, son vocabulaire et quelques règles de grammaire, puis à traduire des phrases simples mot à mot. Écrit en Python avec Tkinter, sans aucune dépendance hors de la bibliothèque standard.

### Fonctionnalités

- **Phonologie et orthographe** : consonnes, voyelles, structures de syllabes (`CV`, `CVC`…) et règles d'écriture (`θ=th`, `ʃ=sh`). L'orthographe s'applique en une seule passe, les phonèmes les plus longs d'abord : les digrammes fonctionnent et les règles ne s'enchaînent jamais.
- **Générateur de mots** : des mots aléatoires qui respectent les sons et les syllabes de la langue ; on ajoute au lexique ceux qui plaisent.
- **Lexique** : mots avec nature, traduction française et anglaise et notes ; export CSV.
- **Morphologie et syntaxe** : suffixes du pluriel et du passé, ordre des mots (SOV, SVO, VSO…), composition de phrases.
- **Traducteur** : français / anglais ↔ langue inventée grâce au lexique, avec glose interlinéaire.
- Projets enregistrés en JSON lisible. Une langue d'exemple, le *Sylvan*, est dans `examples/`.

### Lancer l'outil

Python 3.10 ou plus récent (Tkinter est fourni avec les installeurs officiels Windows et macOS).

```bash
python conlang_studio.py                         # projet vide
python conlang_studio.py examples/sylvan.json    # ouvrir l'exemple
```

### Tests

```bash
python -m unittest discover tests
```

### Organisation du code

| Fichier | Contenu |
| --- | --- |
| `conlang_core.py` | Modèle de données (dataclasses), générateur de mots, orthographe, morphologie, ordre des mots, traducteur. Sans interface, entièrement testé. |
| `conlang_studio.py` | Interface Tkinter (onglets, fenêtres, fichiers) |
| `tests/test_core.py` | Tests unitaires (`unittest`) |
| `examples/sylvan.json` | Langue d'exemple |

## License · Licence

[MIT](LICENSE)
