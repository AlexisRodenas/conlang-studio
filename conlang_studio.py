"""Conlang Studio: a desktop tool to build constructed languages (Tkinter).

Run with:  python conlang_studio.py [project.json]
"""
import csv
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from conlang_core import (PARTS_OF_SPEECH, WORD_ORDERS, ConlangEngine, Lexeme,
                          Orthography, Phonology, Project)

APP_NAME = "Conlang Studio"


def split_list(text: str) -> list:
    return [x.strip() for x in text.split(',') if x.strip()]


class ConlangStudio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.geometry("1100x720")
        self.project = Project()
        self.engine = ConlangEngine(self.project)
        self.current_path = None
        self._build_menu()
        self._build_ui()
        self._update_title()

    # ——— Menu ———
    def _build_menu(self):
        m = tk.Menu(self)
        filem = tk.Menu(m, tearoff=0)
        filem.add_command(label="New", command=self.new_project)
        filem.add_command(label="Open...", command=self.load_project, accelerator="Ctrl+O")
        filem.add_command(label="Save", command=self.save_project, accelerator="Ctrl+S")
        filem.add_command(label="Save As...", command=lambda: self.save_project(save_as=True))
        filem.add_separator()
        filem.add_command(label="Quit", command=self.destroy)
        m.add_cascade(label="File", menu=filem)
        self.config(menu=m)
        self.bind_all("<Control-s>", lambda _e: self.save_project())
        self.bind_all("<Control-o>", lambda _e: self.load_project())

    def _build_ui(self):
        nb = ttk.Notebook(self)
        nb.pack(fill='both', expand=True)

        self.tab_phono = ttk.Frame(nb)
        self.tab_gen = ttk.Frame(nb)
        self.tab_lex = ttk.Frame(nb)
        self.tab_grammar = ttk.Frame(nb)
        self.tab_trans = ttk.Frame(nb)

        nb.add(self.tab_phono, text="Phonology & Orthography")
        nb.add(self.tab_gen, text="Word Generator")
        nb.add(self.tab_lex, text="Lexicon")
        nb.add(self.tab_grammar, text="Morpho/Syntax")
        nb.add(self.tab_trans, text="Translator")

        self._build_phono_tab()
        self._build_gen_tab()
        self._build_lex_tab()
        self._build_grammar_tab()
        self._build_trans_tab()

    # ——— Keeping the project in sync with the form fields ———
    def sync_from_ui(self) -> None:
        """Copy every field of the window into the project.

        Called before generating, composing, translating and saving, so what is on screen
        is always what is used and saved, even without pressing the Apply buttons.
        """
        self.project.name = self.var_name.get().strip() or self.project.name
        self.project.phonology = Phonology(split_list(self.var_cons.get()),
                                           split_list(self.var_vows.get()),
                                           split_list(self.var_patterns.get()))
        rules = {}
        for line in self.txt_ortho.get('1.0', 'end').splitlines():
            if '=' in line:
                ph, gr = line.split('=', 1)
                if ph.strip():
                    rules[ph.strip()] = gr.strip()
        self.project.orthography = Orthography(rules)

        order = self.var_order.get().strip().upper()
        self.project.syntax.basic_word_order = order if order in WORD_ORDERS else 'SOV'
        self.project.morphology.noun_plural_suffix = self.var_pl.get().strip()
        self.project.morphology.verb_past_suffix = self.var_pst.get().strip()
        self.project.syntax.sentence_templates = [
            ln.strip() for ln in self.txt_templates.get('1.0', 'end').splitlines() if ln.strip()]
        self.engine = ConlangEngine(self.project)

    def _update_title(self):
        suffix = f"  [{Path(self.current_path).name}]" if self.current_path else ""
        self.title(f"{APP_NAME} — {self.project.name}{suffix}")

    # ——— Phonology tab ———
    def _build_phono_tab(self):
        f = self.tab_phono
        pad = {'padx': 8, 'pady': 6}

        frm = ttk.Frame(f)
        frm.pack(fill='x', **pad)
        ttk.Label(frm, text="Language Name:").grid(row=0, column=0, sticky='w')
        self.var_name = tk.StringVar(value=self.project.name)
        ttk.Entry(frm, textvariable=self.var_name, width=30).grid(row=0, column=1, sticky='w')

        frm2 = ttk.Frame(f)
        frm2.pack(fill='x', **pad)
        ttk.Label(frm2, text="Consonants (comma-separated)").grid(row=0, column=0, sticky='w')
        self.var_cons = tk.StringVar(value=','.join(self.project.phonology.consonants))
        ttk.Entry(frm2, textvariable=self.var_cons, width=80).grid(row=1, column=0, sticky='we', columnspan=4)

        ttk.Label(frm2, text="Vowels (comma-separated)").grid(row=2, column=0, sticky='w')
        self.var_vows = tk.StringVar(value=','.join(self.project.phonology.vowels))
        ttk.Entry(frm2, textvariable=self.var_vows, width=80).grid(row=3, column=0, sticky='we', columnspan=4)

        ttk.Label(frm2, text="Syllable Patterns (e.g., CV,CVC,VC)").grid(row=4, column=0, sticky='w')
        self.var_patterns = tk.StringVar(value=','.join(self.project.phonology.syllable_patterns))
        ttk.Entry(frm2, textvariable=self.var_patterns, width=80).grid(row=5, column=0, sticky='we', columnspan=4)

        ttk.Label(f, text="Orthography Map (one per line: phoneme=grapheme)").pack(anchor='w', **pad)
        self.txt_ortho = tk.Text(f, height=10)
        self.txt_ortho.pack(fill='both', expand=True, **pad)

        ttk.Button(f, text="Apply Settings", command=self.apply_settings).pack(anchor='e', **pad)

    def apply_settings(self):
        self.sync_from_ui()
        self._update_title()
        messagebox.showinfo("Applied", "Settings updated.")

    # ——— Word generator tab ———
    def _build_gen_tab(self):
        f = self.tab_gen
        pad = {'padx': 8, 'pady': 6}
        ctl = ttk.Frame(f)
        ctl.pack(fill='x', **pad)
        ttk.Label(ctl, text="# Words:").grid(row=0, column=0)
        self.var_nwords = tk.StringVar(value="10")
        ttk.Spinbox(ctl, textvariable=self.var_nwords, from_=1, to=500, width=6).grid(row=0, column=1)
        ttk.Label(ctl, text="Syllables min-max:").grid(row=0, column=2, padx=(12, 0))
        self.var_smin = tk.StringVar(value="1")
        self.var_smax = tk.StringVar(value="3")
        ttk.Spinbox(ctl, textvariable=self.var_smin, from_=1, to=10, width=4).grid(row=0, column=3)
        ttk.Spinbox(ctl, textvariable=self.var_smax, from_=1, to=10, width=4).grid(row=0, column=4)
        ttk.Button(ctl, text="Generate", command=self.generate_words).grid(row=0, column=5, padx=6)

        self.gen_list = tk.Listbox(f, height=20, selectmode='extended')
        self.gen_list.pack(fill='both', expand=True, **pad)

        addfrm = ttk.Frame(f)
        addfrm.pack(fill='x', **pad)
        ttk.Label(addfrm, text="Add selected to Lexicon as POS:").grid(row=0, column=0)
        self.var_pos = tk.StringVar(value='noun')
        ttk.Combobox(addfrm, textvariable=self.var_pos, values=PARTS_OF_SPEECH, width=10,
                     state='readonly').grid(row=0, column=1)
        ttk.Button(addfrm, text="Add to Lexicon", command=self.add_selected_to_lexicon).grid(row=0, column=2, padx=6)

    def _int(self, var, default):
        try:
            return int(var.get())
        except ValueError:
            return default

    def generate_words(self):
        self.sync_from_ui()
        n = max(1, self._int(self.var_nwords, 10))
        smin = max(1, self._int(self.var_smin, 1))
        smax = max(smin, self._int(self.var_smax, 3))
        try:
            words = [self.engine.gen_word(smin, smax) for _ in range(n)]
        except ValueError as e:
            messagebox.showwarning("Cannot generate", str(e))
            return
        self.gen_list.delete(0, 'end')
        for w in words:
            self.gen_list.insert('end', w)

    def add_selected_to_lexicon(self):
        sel = self.gen_list.curselection()
        if not sel:
            messagebox.showwarning("No selection", "Select words to add.")
            return
        pos = self.var_pos.get()
        for idx in sel:
            self.project.lexicon.append(Lexeme(form=self.gen_list.get(idx), pos=pos))
        self.refresh_lexicon()
        messagebox.showinfo("Added", f"{len(sel)} item(s) added to lexicon.")

    # ——— Lexicon tab ———
    def _build_lex_tab(self):
        f = self.tab_lex
        pad = {'padx': 8, 'pady': 6}

        cols = ('form', 'pos', 'fr', 'en', 'notes')
        self.tree = ttk.Treeview(f, columns=cols, show='headings', height=20)
        for c in cols:
            self.tree.heading(c, text=c.upper())
            self.tree.column(c, width=160 if c != 'notes' else 260)
        self.tree.pack(fill='both', expand=True, **pad)
        self.tree.bind('<Double-1>', lambda _e: self.lex_edit())

        btns = ttk.Frame(f)
        btns.pack(fill='x', **pad)
        ttk.Button(btns, text="Add", command=self.lex_add).pack(side='left')
        ttk.Button(btns, text="Edit", command=self.lex_edit).pack(side='left', padx=4)
        ttk.Button(btns, text="Delete", command=self.lex_del).pack(side='left')
        ttk.Button(btns, text="Export CSV", command=self.lex_export_csv).pack(side='right')

        self.refresh_lexicon()

    def refresh_lexicon(self):
        self.tree.delete(*self.tree.get_children())
        for i, lx in enumerate(self.project.lexicon):
            self.tree.insert('', 'end', iid=str(i), values=(lx.form, lx.pos, lx.fr, lx.en, lx.notes))

    def lex_add(self):
        self._lex_dialog()

    def lex_edit(self):
        sel = self.tree.selection()
        if sel:
            self._lex_dialog(int(sel[0]))

    def lex_del(self):
        sel = self.tree.selection()
        if not sel:
            return
        # Delete from the end so the other indexes stay valid
        for idx in sorted((int(s) for s in sel), reverse=True):
            del self.project.lexicon[idx]
        self.refresh_lexicon()

    def lex_export_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if not path:
            return
        try:
            with open(path, 'w', newline='', encoding='utf-8') as f:
                w = csv.writer(f)
                w.writerow(["form", "pos", "fr", "en", "notes"])
                for lx in self.project.lexicon:
                    w.writerow([lx.form, lx.pos, lx.fr, lx.en, lx.notes])
        except OSError as e:
            messagebox.showerror("Error", f"Failed to export: {e}")
            return
        messagebox.showinfo("Exported", f"Saved to {path}")

    def _lex_dialog(self, index=None):
        win = tk.Toplevel(self)
        win.title("Lexeme")
        win.transient(self)
        entries = {}
        labels = ["form", "pos", "fr", "en", "notes"]
        defaults = {k: "" for k in labels}
        defaults['pos'] = 'noun'
        if index is not None:
            lx = self.project.lexicon[index]
            defaults = {"form": lx.form, "pos": lx.pos, "fr": lx.fr, "en": lx.en, "notes": lx.notes}
        for i, k in enumerate(labels):
            ttk.Label(win, text=k.upper() + ":").grid(row=i, column=0, sticky='e', padx=6, pady=4)
            var = tk.StringVar(value=defaults[k])
            if k == 'pos':
                ent = ttk.Combobox(win, textvariable=var, values=PARTS_OF_SPEECH, width=48)
            else:
                ent = ttk.Entry(win, textvariable=var, width=50)
            ent.grid(row=i, column=1, sticky='w', padx=6, pady=4)
            entries[k] = var

        def save():
            data = {k: v.get().strip() for k, v in entries.items()}
            if not data['form']:
                messagebox.showwarning("Required", "'form' is required", parent=win)
                return
            data['pos'] = data['pos'] or 'noun'
            if index is None:
                self.project.lexicon.append(Lexeme(**data))
            else:
                self.project.lexicon[index] = Lexeme(**data)
            self.refresh_lexicon()
            win.destroy()

        ttk.Button(win, text="Save", command=save).grid(row=len(labels), column=1, sticky='e', padx=6, pady=8)
        win.bind('<Return>', lambda _e: save())

    # ——— Morphology / syntax tab ———
    def _build_grammar_tab(self):
        f = self.tab_grammar
        pad = {'padx': 8, 'pady': 6}

        top = ttk.Frame(f)
        top.pack(fill='x', **pad)
        ttk.Label(top, text="Basic Word Order:").pack(side='left')
        self.var_order = tk.StringVar(value=self.project.syntax.basic_word_order)
        ttk.Combobox(top, textvariable=self.var_order, values=WORD_ORDERS, width=6,
                     state='readonly').pack(side='left', padx=6)

        morph = ttk.LabelFrame(f, text="Morphology (suffixes)")
        morph.pack(fill='x', **pad)
        ttk.Label(morph, text="Noun plural suffix:").grid(row=0, column=0, sticky='e')
        self.var_pl = tk.StringVar(value=self.project.morphology.noun_plural_suffix)
        ttk.Entry(morph, textvariable=self.var_pl, width=12).grid(row=0, column=1, sticky='w', padx=6)
        ttk.Label(morph, text="Verb past suffix:").grid(row=0, column=2, sticky='e')
        self.var_pst = tk.StringVar(value=self.project.morphology.verb_past_suffix)
        ttk.Entry(morph, textvariable=self.var_pst, width=12).grid(row=0, column=3, sticky='w', padx=6)

        tmpl = ttk.LabelFrame(f, text="Sentence Templates (notes, one per line; use {S} {O} {V} and optional {Adj})")
        tmpl.pack(fill='both', expand=True, **pad)
        self.txt_templates = tk.Text(tmpl, height=8)
        self.txt_templates.pack(fill='both', expand=True, **pad)
        self.txt_templates.insert('1.0', '\n'.join(self.project.syntax.sentence_templates))

        ttk.Button(f, text="Apply Morpho/Syntax", command=self.apply_settings).pack(anchor='e', **pad)

        test = ttk.LabelFrame(f, text="Quick Test")
        test.pack(fill='x', **pad)
        self.var_s = tk.StringVar()
        self.var_v = tk.StringVar()
        self.var_o = tk.StringVar()
        self.var_adj = tk.StringVar()
        self.var_s_pl = tk.BooleanVar()
        self.var_o_pl = tk.BooleanVar()
        self.var_v_pst = tk.BooleanVar()
        ttk.Label(test, text="S (noun)").grid(row=0, column=0)
        ttk.Entry(test, textvariable=self.var_s, width=14).grid(row=0, column=1)
        ttk.Checkbutton(test, text="plural", variable=self.var_s_pl).grid(row=1, column=1)
        ttk.Label(test, text="V (verb)").grid(row=0, column=2)
        ttk.Entry(test, textvariable=self.var_v, width=14).grid(row=0, column=3)
        ttk.Checkbutton(test, text="past", variable=self.var_v_pst).grid(row=1, column=3)
        ttk.Label(test, text="O (noun)").grid(row=0, column=4)
        ttk.Entry(test, textvariable=self.var_o, width=14).grid(row=0, column=5)
        ttk.Checkbutton(test, text="plural", variable=self.var_o_pl).grid(row=1, column=5)
        ttk.Label(test, text="Adj (optional)").grid(row=0, column=6)
        ttk.Entry(test, textvariable=self.var_adj, width=14).grid(row=0, column=7)
        ttk.Button(test, text="Compose", command=self.compose_test).grid(row=0, column=8, padx=6)
        self.lbl_out = ttk.Label(test, text="→ ")
        self.lbl_out.grid(row=2, column=0, columnspan=9, sticky='w', pady=6)

    def compose_test(self):
        self.sync_from_ui()
        roles = {}
        if self.var_s.get().strip():
            roles['S'] = (self.var_s.get().strip(), 'noun', {'pl'} if self.var_s_pl.get() else set())
        if self.var_v.get().strip():
            roles['V'] = (self.var_v.get().strip(), 'verb', {'pst'} if self.var_v_pst.get() else set())
        if self.var_o.get().strip():
            roles['O'] = (self.var_o.get().strip(), 'noun', {'pl'} if self.var_o_pl.get() else set())
        if self.var_adj.get().strip():
            roles['Adj'] = (self.var_adj.get().strip(), 'adj', set())
        self.lbl_out.configure(text=f"→ {self.engine.linearize(roles)}")

    # ——— Translator tab ———
    def _build_trans_tab(self):
        f = self.tab_trans
        pad = {'padx': 8, 'pady': 6}

        top = ttk.Frame(f)
        top.pack(fill='x', **pad)
        ttk.Label(top, text="Translate:").pack(side='left')
        self.var_src = tk.StringVar(value='fr')
        ttk.Combobox(top, textvariable=self.var_src, values=['fr', 'en', 'con'], width=5,
                     state='readonly').pack(side='left', padx=6)
        ttk.Label(top, text="→").pack(side='left')
        self.var_tgt = tk.StringVar(value='con')
        ttk.Combobox(top, textvariable=self.var_tgt, values=['con', 'fr', 'en'], width=5,
                     state='readonly').pack(side='left', padx=6)
        ttk.Button(top, text="Translate", command=self.translate_now).pack(side='left', padx=6)

        self.txt_src = tk.Text(f, height=8)
        self.txt_src.pack(fill='both', expand=False, **pad)
        self.txt_out = tk.Text(f, height=10)
        self.txt_out.pack(fill='both', expand=True, **pad)

        hint = (
            "Hint: the translator is dictionary-based.\n"
            "Add entries in the Lexicon tab with FR/EN glosses matching your input words.\n"
            "Punctuation is preserved, unknown words remain unchanged."
        )
        ttk.Label(f, text=hint).pack(anchor='w', **pad)

    def translate_now(self):
        src = self.txt_src.get('1.0', 'end').strip()
        if not src:
            return
        result = self.engine.translate_text(src, self.var_src.get(), self.var_tgt.get())
        self.txt_out.delete('1.0', 'end')
        self.txt_out.insert('1.0', f"{result['output']}\n\nInterlinear gloss:\nSRC: {result['source']}\n"
                                   f"POS: {result['pos']}\n")

    # ——— Files ———
    def new_project(self):
        if not messagebox.askyesno("New Project", "Discard current project and create a new one?"):
            return
        self.project = Project()
        self.engine = ConlangEngine(self.project)
        self.current_path = None  # so "Save" never overwrites the previous file
        self._reload_ui_from_project()

    def load_project(self):
        path = filedialog.askopenfilename(filetypes=[("Conlang JSON", "*.json")])
        if path:
            self.open_path(path)

    def open_path(self, path):
        try:
            self.project = Project.load(path)
        except (OSError, ValueError, TypeError, AttributeError) as e:
            messagebox.showerror("Error", f"Failed to load: {e}")
            return
        self.engine = ConlangEngine(self.project)
        self.current_path = path
        self._reload_ui_from_project()

    def save_project(self, save_as=False):
        self.sync_from_ui()
        path = self.current_path
        if save_as or not path:
            path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Conlang JSON", "*.json")],
                                                initialfile=f"{self.project.name}.json")
            if not path:
                return
        try:
            self.project.save(path)
        except OSError as e:
            messagebox.showerror("Error", f"Failed to save: {e}")
            return
        self.current_path = path
        self._update_title()

    def _reload_ui_from_project(self):
        self.var_name.set(self.project.name)
        self.var_cons.set(','.join(self.project.phonology.consonants))
        self.var_vows.set(','.join(self.project.phonology.vowels))
        self.var_patterns.set(','.join(self.project.phonology.syllable_patterns))
        self.txt_ortho.delete('1.0', 'end')
        if self.project.orthography.map:
            self.txt_ortho.insert('1.0', '\n'.join(f"{k}={v}" for k, v in self.project.orthography.map.items()))
        self.refresh_lexicon()
        self.var_order.set(self.project.syntax.basic_word_order)
        self.var_pl.set(self.project.morphology.noun_plural_suffix)
        self.var_pst.set(self.project.morphology.verb_past_suffix)
        self.txt_templates.delete('1.0', 'end')
        self.txt_templates.insert('1.0', '\n'.join(self.project.syntax.sentence_templates))
        self._update_title()


if __name__ == '__main__':
    app = ConlangStudio()
    if len(sys.argv) > 1:
        app.open_path(sys.argv[1])
    app.mainloop()
