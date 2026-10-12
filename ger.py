"""GER - Gerenciador de Tarefas

App desktop (tkinter, sem dependências externas) para organizar tarefas com
prioridade, categoria e prazo. Os dados ficam salvos em `tarefas.json`, ao
lado deste arquivo.

Executar:  python ger.py
"""
from __future__ import annotations

import json
import os
import sys
import tkinter as tk
import uuid
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

ARQUIVO = Path(__file__).resolve().parent / "tarefas.json"

PRIORIDADES = ["Alta", "Média", "Baixa"]
ICONE_PRIORIDADE = {"Alta": "▲ Alta", "Média": "● Média", "Baixa": "▼ Baixa"}
PESO_PRIORIDADE = {"Alta": 0, "Média": 1, "Baixa": 2}
FILTROS_STATUS = ["Todas", "Pendentes", "Concluídas", "Atrasadas"]
ORDENACOES = ["Prazo", "Prioridade", "Mais recentes", "Nome (A-Z)"]
DIAS_SEMANA = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]

# Paleta (tema escuro)
BG = "#0f1419"
PANEL = "#171d25"
CARD = "#1e2630"
BORDA = "#2b3644"
FG = "#e6edf3"
MUTED = "#8b98a5"
ACCENT = "#3b82f6"
ACCENT_HOVER = "#2563eb"
VERDE = "#22c55e"
VERMELHO = "#ef4444"
AMBAR = "#f59e0b"


# --------------------------------------------------------------------------
# Modelo e armazenamento
# --------------------------------------------------------------------------
@dataclass
class Tarefa:
    titulo: str
    prioridade: str = "Média"
    categoria: str = ""
    prazo: str | None = None          # ISO: AAAA-MM-DD
    concluida: bool = False
    criada_em: str = ""
    concluida_em: str | None = None
    id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = uuid.uuid4().hex
        if not self.criada_em:
            self.criada_em = datetime.now().isoformat(timespec="seconds")

    def data_prazo(self) -> date | None:
        return date.fromisoformat(self.prazo) if self.prazo else None

    def atrasada(self, hoje: date | None = None) -> bool:
        prazo = self.data_prazo()
        return bool(prazo and not self.concluida and prazo < (hoje or date.today()))

    def alternar(self) -> None:
        self.concluida = not self.concluida
        self.concluida_em = (
            datetime.now().isoformat(timespec="seconds") if self.concluida else None
        )


def parse_data(texto: str) -> str | None:
    """Converte 'dd/mm', 'dd/mm/aa' ou 'dd/mm/aaaa' em ISO. Vazio -> None."""
    texto = texto.strip()
    if not texto:
        return None
    if texto.count("/") == 1:
        texto += f"/{date.today().year}"
    for formato in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue
    raise ValueError("Data inválida. Use dd/mm/aaaa (ex.: 25/12/2026).")


def formatar_data(iso: str | None) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y") if iso else ""


def texto_prazo(t: Tarefa, hoje: date | None = None) -> str:
    hoje = hoje or date.today()
    prazo = t.data_prazo()
    if not prazo:
        return "—"
    base = formatar_data(t.prazo)
    if t.concluida:
        return base
    dif = (prazo - hoje).days
    if dif == 0:
        return f"{base}  ·  hoje"
    if dif == 1:
        return f"{base}  ·  amanhã"
    if dif < 0:
        return f"{base}  ·  atrasada {-dif}d"
    return base


class Repositorio:
    """Lê e grava as tarefas em JSON (gravação atômica)."""

    def __init__(self, caminho: Path = ARQUIVO):
        self.caminho = Path(caminho)
        self.tarefas: list[Tarefa] = []
        self.aviso: str | None = None
        self.carregar()

    def carregar(self) -> None:
        if not self.caminho.exists():
            return
        try:
            dados = json.loads(self.caminho.read_text(encoding="utf-8"))
            self.tarefas = [Tarefa(**d) for d in dados]
        except (json.JSONDecodeError, TypeError, OSError):
            backup = self.caminho.with_suffix(".json.bak")
            try:
                os.replace(self.caminho, backup)
                self.aviso = f"O arquivo de tarefas estava corrompido. Cópia salva em {backup.name}."
            except OSError:
                self.aviso = "Não foi possível ler o arquivo de tarefas."
            self.tarefas = []

    def salvar(self) -> None:
        tmp = self.caminho.with_suffix(".tmp")
        conteudo = json.dumps([asdict(t) for t in self.tarefas], ensure_ascii=False, indent=2)
        tmp.write_text(conteudo, encoding="utf-8")
        os.replace(tmp, self.caminho)

    def categorias(self) -> list[str]:
        return sorted({t.categoria for t in self.tarefas if t.categoria}, key=str.lower)


def filtrar_e_ordenar(tarefas, busca="", status="Todas", categoria="Todas",
                      ordem="Prazo", hoje=None) -> list[Tarefa]:
    hoje = hoje or date.today()
    busca = busca.strip().lower()
    saida = []
    for t in tarefas:
        if busca and busca not in t.titulo.lower() and busca not in t.categoria.lower():
            continue
        if status == "Pendentes" and t.concluida:
            continue
        if status == "Concluídas" and not t.concluida:
            continue
        if status == "Atrasadas" and not t.atrasada(hoje):
            continue
        if categoria != "Todas" and t.categoria != categoria:
            continue
        saida.append(t)

    chaves = {
        "Prazo": lambda t: (t.prazo or "9999-12-31", PESO_PRIORIDADE[t.prioridade]),
        "Prioridade": lambda t: (PESO_PRIORIDADE[t.prioridade], t.prazo or "9999-12-31"),
        "Mais recentes": lambda t: -datetime.fromisoformat(t.criada_em).timestamp(),
        "Nome (A-Z)": lambda t: t.titulo.lower(),
    }
    # Pendentes sempre antes das concluídas
    saida.sort(key=lambda t: (t.concluida, chaves[ordem](t)))
    return saida


# --------------------------------------------------------------------------
# Janela de criar/editar tarefa
# --------------------------------------------------------------------------
class DialogoTarefa(tk.Toplevel):
    def __init__(self, master, categorias: list[str], tarefa: Tarefa | None = None):
        super().__init__(master)
        self.resultado: dict | None = None
        self.title("Editar tarefa" if tarefa else "Nova tarefa")
        self.configure(bg=PANEL, padx=22, pady=20)
        self.resizable(False, False)
        self.transient(master)

        self.var_titulo = tk.StringVar(value=tarefa.titulo if tarefa else "")
        self.var_prio = tk.StringVar(value=tarefa.prioridade if tarefa else "Média")
        self.var_cat = tk.StringVar(value=tarefa.categoria if tarefa else "")
        self.var_prazo = tk.StringVar(value=formatar_data(tarefa.prazo) if tarefa else "")

        def rotulo(texto, linha):
            ttk.Label(self, text=texto, style="Campo.TLabel").grid(
                row=linha, column=0, columnspan=4, sticky="w", pady=(10, 3))

        rotulo("Título", 0)
        self.ent_titulo = ttk.Entry(self, textvariable=self.var_titulo, width=46)
        self.ent_titulo.grid(row=1, column=0, columnspan=4, sticky="ew")

        rotulo("Prioridade", 2)
        ttk.Combobox(self, textvariable=self.var_prio, values=PRIORIDADES,
                     state="readonly", width=12).grid(row=3, column=0, columnspan=2, sticky="w")

        rotulo("Categoria (escolha ou digite uma nova)", 4)
        ttk.Combobox(self, textvariable=self.var_cat, values=categorias,
                     width=26).grid(row=5, column=0, columnspan=4, sticky="w")

        rotulo("Prazo (dd/mm/aaaa, opcional)", 6)
        ttk.Entry(self, textvariable=self.var_prazo, width=14).grid(row=7, column=0, sticky="w")
        for i, (nome, dias) in enumerate([("Hoje", 0), ("Amanhã", 1), ("+7 dias", 7)], start=1):
            ttk.Button(self, text=nome, style="Mini.TButton",
                       command=lambda d=dias: self.var_prazo.set(
                           formatar_data((date.today() + timedelta(days=d)).isoformat()))
                       ).grid(row=7, column=i, sticky="w", padx=(8, 0))

        barra = tk.Frame(self, bg=PANEL)
        barra.grid(row=8, column=0, columnspan=4, sticky="e", pady=(22, 0))
        ttk.Button(barra, text="Cancelar", command=self.destroy).pack(side="left", padx=(0, 8))
        ttk.Button(barra, text="Salvar", style="Accent.TButton",
                   command=self.salvar).pack(side="left")

        self.bind("<Return>", lambda e: self.salvar())
        self.bind("<Escape>", lambda e: self.destroy())
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - self.winfo_width()) // 2
        y = master.winfo_rooty() + (master.winfo_height() - self.winfo_height()) // 3
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")
        self.grab_set()
        self.ent_titulo.focus_set()
        self.ent_titulo.icursor("end")
        self.wait_window(self)

    def salvar(self) -> None:
        titulo = self.var_titulo.get().strip()
        if not titulo:
            messagebox.showwarning("Título obrigatório", "Digite um título para a tarefa.", parent=self)
            return
        try:
            prazo = parse_data(self.var_prazo.get())
        except ValueError as erro:
            messagebox.showwarning("Prazo inválido", str(erro), parent=self)
            return
        self.resultado = {
            "titulo": titulo,
            "prioridade": self.var_prio.get(),
            "categoria": self.var_cat.get().strip(),
            "prazo": prazo,
        }
        self.destroy()


# --------------------------------------------------------------------------
# Janela principal
# --------------------------------------------------------------------------
class App(tk.Tk):
    def __init__(self, repo: Repositorio | None = None):
        super().__init__()
        self.repo = repo or Repositorio()
        self.removidas: list[Tarefa] = []     # para desfazer
        self._timer_status = None

        self.title("GER · Gerenciador de Tarefas")
        self.geometry("980x660")
        self.minsize(820, 540)
        self.configure(bg=BG)

        self._estilo()
        self._montar()
        self._atalhos()
        self.atualizar()
        if self.repo.aviso:
            self.after(300, lambda: messagebox.showwarning("Atenção", self.repo.aviso, parent=self))

    # ---------- visual ----------
    def _estilo(self) -> None:
        s = ttk.Style(self)
        s.theme_use("clam")
        base = tkfont.nametofont("TkDefaultFont")
        base.configure(family="Segoe UI", size=10)
        self.fonte_negrito = tkfont.Font(family="Segoe UI", size=10, weight="bold")
        self.fonte_riscada = tkfont.Font(family="Segoe UI", size=10, overstrike=True)

        s.configure(".", background=BG, foreground=FG, fieldbackground=CARD,
                    bordercolor=BORDA, lightcolor=BORDA, darkcolor=BORDA, troughcolor=CARD)
        s.configure("TLabel", background=BG, foreground=FG)
        s.configure("Campo.TLabel", background=PANEL, foreground=MUTED, font=("Segoe UI", 9))
        s.configure("TEntry", fieldbackground=CARD, foreground=FG, insertcolor=FG,
                    padding=6, bordercolor=BORDA)
        s.map("TEntry", bordercolor=[("focus", ACCENT)])
        s.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=FG,
                    arrowcolor=FG, padding=5, bordercolor=BORDA)
        s.map("TCombobox", fieldbackground=[("readonly", CARD)],
              foreground=[("readonly", FG)], bordercolor=[("focus", ACCENT)])
        self.option_add("*TCombobox*Listbox.background", CARD)
        self.option_add("*TCombobox*Listbox.foreground", FG)
        self.option_add("*TCombobox*Listbox.selectBackground", ACCENT)

        s.configure("TButton", background=CARD, foreground=FG, padding=(14, 7),
                    borderwidth=1, focusthickness=0, bordercolor=BORDA)
        s.map("TButton", background=[("active", BORDA)])
        s.configure("Accent.TButton", background=ACCENT, foreground="white", bordercolor=ACCENT)
        s.map("Accent.TButton", background=[("active", ACCENT_HOVER)])
        s.configure("Mini.TButton", padding=(8, 5))

        s.configure("Horizontal.TProgressbar", background=VERDE, troughcolor=CARD,
                    bordercolor=CARD, lightcolor=VERDE, darkcolor=VERDE, thickness=8)

        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                    rowheight=34, borderwidth=0, bordercolor=PANEL)
        s.configure("Treeview.Heading", background=CARD, foreground=MUTED, relief="flat",
                    padding=(8, 8), font=("Segoe UI", 9, "bold"))
        s.map("Treeview.Heading", background=[("active", CARD)])
        s.map("Treeview", background=[("selected", "#27415f")],
              foreground=[("selected", "white")])
        s.configure("Vertical.TScrollbar", background=CARD, troughcolor=PANEL,
                    bordercolor=PANEL, arrowcolor=MUTED)

        # Correção conhecida: tags de cor do Treeview não funcionam em alguns Tk 8.6.x
        def mapa_corrigido(opcao):
            return [e for e in s.map("Treeview", query_opt=opcao)
                    if e[:2] != ("!disabled", "!selected")]
        s.map("Treeview", foreground=mapa_corrigido("foreground"),
              background=mapa_corrigido("background"))

    def _montar(self) -> None:
        raiz = tk.Frame(self, bg=BG, padx=24, pady=20)
        raiz.pack(fill="both", expand=True)

        # Cabeçalho
        topo = tk.Frame(raiz, bg=BG)
        topo.pack(fill="x")
        tk.Label(topo, text="Minhas tarefas", bg=BG, fg=FG,
                 font=("Segoe UI", 20, "bold")).pack(side="left")
        hoje = date.today()
        tk.Label(topo, bg=BG, fg=MUTED, font=("Segoe UI", 10),
                 text=f"{DIAS_SEMANA[hoje.weekday()]}, {hoje.day} de {MESES[hoje.month - 1]}"
                 ).pack(side="right", anchor="s")

        # Cartões de estatística
        cards = tk.Frame(raiz, bg=BG)
        cards.pack(fill="x", pady=(16, 8))
        self.lbl_stats = {}
        for i, (chave, titulo, cor) in enumerate([
            ("total", "Total", FG), ("pendentes", "Pendentes", AMBAR),
            ("concluidas", "Concluídas", VERDE), ("atrasadas", "Atrasadas", VERMELHO),
        ]):
            cards.columnconfigure(i, weight=1, uniform="card")
            card = tk.Frame(cards, bg=CARD, padx=16, pady=12,
                            highlightbackground=BORDA, highlightthickness=1)
            card.grid(row=0, column=i, sticky="ew", padx=(0 if i == 0 else 10, 0))
            num = tk.Label(card, text="0", bg=CARD, fg=cor, font=("Segoe UI", 22, "bold"))
            num.pack(anchor="w")
            tk.Label(card, text=titulo, bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w")
            self.lbl_stats[chave] = num

        prog = tk.Frame(raiz, bg=BG)
        prog.pack(fill="x", pady=(2, 14))
        self.barra = ttk.Progressbar(prog, maximum=100)
        self.barra.pack(side="left", fill="x", expand=True)
        self.lbl_prog = tk.Label(prog, text="0% concluído", bg=BG, fg=MUTED,
                                 font=("Segoe UI", 9), width=14, anchor="e")
        self.lbl_prog.pack(side="left", padx=(10, 0))

        # Barra de ferramentas
        ferr = tk.Frame(raiz, bg=BG)
        ferr.pack(fill="x", pady=(0, 10))
        ttk.Button(ferr, text="+  Nova tarefa", style="Accent.TButton",
                   command=self.nova).pack(side="left")

        self.var_busca = tk.StringVar()
        self.var_status = tk.StringVar(value="Todas")
        self.var_cat = tk.StringVar(value="Todas")
        self.var_ordem = tk.StringVar(value="Prazo")

        self.ent_busca = ttk.Entry(ferr, textvariable=self.var_busca, width=15)
        self.ent_busca.pack(side="left", padx=(14, 0))
        tk.Label(ferr, text="Buscar", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(6, 12))

        self.cb_status = ttk.Combobox(ferr, textvariable=self.var_status, values=FILTROS_STATUS,
                                      state="readonly", width=10)
        self.cb_status.pack(side="left", padx=(0, 6))
        self.cb_cat = ttk.Combobox(ferr, textvariable=self.var_cat, values=["Todas"],
                                   state="readonly", width=11)
        self.cb_cat.pack(side="left", padx=(0, 6))
        self.cb_ordem = ttk.Combobox(ferr, textvariable=self.var_ordem, values=ORDENACOES,
                                     state="readonly", width=11)
        self.cb_ordem.pack(side="left")
        tk.Label(ferr, text="Ordenar", bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack(side="left", padx=(6, 0))

        for var in (self.var_busca, self.var_status, self.var_cat, self.var_ordem):
            var.trace_add("write", lambda *a: self.atualizar())

        # Lista
        caixa = tk.Frame(raiz, bg=PANEL, highlightbackground=BORDA, highlightthickness=1)
        caixa.pack(fill="both", expand=True)
        colunas = ("ok", "titulo", "prioridade", "categoria", "prazo")
        self.arvore = ttk.Treeview(caixa, columns=colunas, show="headings", selectmode="browse")
        for col, texto, larg, esticar, anc in [
            ("ok", "", 44, False, "center"), ("titulo", "Tarefa", 320, True, "w"),
            ("prioridade", "Prioridade", 100, False, "w"), ("categoria", "Categoria", 130, False, "w"),
            ("prazo", "Prazo", 215, False, "w"),
        ]:
            self.arvore.heading(col, text=texto, anchor=anc)
            self.arvore.column(col, width=larg, stretch=esticar, anchor=anc, minwidth=larg if not esticar else 160)
        rolagem = ttk.Scrollbar(caixa, orient="vertical", command=self.arvore.yview)
        self.arvore.configure(yscrollcommand=rolagem.set)
        self.arvore.pack(side="left", fill="both", expand=True)
        rolagem.pack(side="right", fill="y")

        self.arvore.tag_configure("feita", foreground=MUTED, font=self.fonte_riscada)
        self.arvore.tag_configure("atrasada", foreground="#ff8a8a")
        self.arvore.tag_configure("alta", font=self.fonte_negrito)

        self.lbl_vazio = tk.Label(self.arvore, bg=PANEL, fg=MUTED, font=("Segoe UI", 11), justify="center")

        # Barra de ações
        acoes = tk.Frame(raiz, bg=BG)
        acoes.pack(fill="x", pady=(12, 0))
        ttk.Button(acoes, text="Concluir / Reabrir", command=self.alternar).pack(side="left")
        ttk.Button(acoes, text="Editar", command=self.editar).pack(side="left", padx=8)
        ttk.Button(acoes, text="Remover", command=self.remover).pack(side="left")
        ttk.Button(acoes, text="Limpar concluídas", command=self.limpar_concluidas).pack(side="right")
        self.btn_desfazer = ttk.Button(acoes, text="Desfazer", command=self.desfazer)
        self.btn_desfazer.pack(side="right", padx=8)

        self.lbl_status = tk.Label(raiz, text="", bg=BG, fg=MUTED, font=("Segoe UI", 9), anchor="w")
        self.lbl_status.pack(fill="x", pady=(10, 0))

        # Menu de contexto
        self.menu = tk.Menu(self, tearoff=0, bg=CARD, fg=FG, activebackground=ACCENT,
                            activeforeground="white", bd=0)
        self.menu.add_command(label="Concluir / Reabrir", command=self.alternar)
        self.menu.add_command(label="Editar", command=self.editar)
        self.menu.add_separator()
        self.menu.add_command(label="Remover", command=self.remover)

    def _atalhos(self) -> None:
        self.bind("<Control-n>", lambda e: self.nova())
        self.bind("<Control-f>", lambda e: (self.ent_busca.focus_set(), self.ent_busca.select_range(0, "end")))
        self.bind("<Control-z>", self._atalho_desfazer)
        self.bind("<Escape>", lambda e: self.var_busca.set("") or self.arvore.focus_set())
        self.arvore.bind("<Double-1>", lambda e: self.editar() if self.arvore.identify_row(e.y) else None)
        self.arvore.bind("<Return>", lambda e: (self.editar(), "break")[1])
        self.arvore.bind("<space>", lambda e: (self.alternar(), "break")[1])
        self.arvore.bind("<Delete>", lambda e: self.remover())
        self.arvore.bind("<Button-3>", self._menu_contexto)

    # ---------- dados -> tela ----------
    def atualizar(self) -> None:
        selecionada = self.arvore.selection()
        categorias = self.repo.categorias()
        self.cb_cat.configure(values=["Todas"] + categorias)
        if self.var_cat.get() not in ["Todas"] + categorias:
            self.var_cat.set("Todas")
            return  # o trace chama atualizar() de novo

        hoje = date.today()
        visiveis = filtrar_e_ordenar(self.repo.tarefas, self.var_busca.get(), self.var_status.get(),
                                     self.var_cat.get(), self.var_ordem.get(), hoje)
        self.arvore.delete(*self.arvore.get_children())
        for t in visiveis:
            tags = []
            if t.concluida:
                tags.append("feita")
            elif t.atrasada(hoje):
                tags.append("atrasada")
            if t.prioridade == "Alta" and not t.concluida:
                tags.append("alta")
            self.arvore.insert("", "end", iid=t.id, tags=tags, values=(
                "✔" if t.concluida else "○", t.titulo, ICONE_PRIORIDADE[t.prioridade],
                t.categoria or "—", texto_prazo(t, hoje)))
        for iid in selecionada:
            if self.arvore.exists(iid):
                self.arvore.selection_set(iid)
                self.arvore.focus(iid)

        total = len(self.repo.tarefas)
        feitas = sum(t.concluida for t in self.repo.tarefas)
        atrasadas = sum(t.atrasada(hoje) for t in self.repo.tarefas)
        self.lbl_stats["total"].configure(text=str(total))
        self.lbl_stats["pendentes"].configure(text=str(total - feitas))
        self.lbl_stats["concluidas"].configure(text=str(feitas))
        self.lbl_stats["atrasadas"].configure(text=str(atrasadas))
        pct = round(feitas * 100 / total) if total else 0
        self.barra["value"] = pct
        self.lbl_prog.configure(text=f"{pct}% concluído")

        if visiveis:
            self.lbl_vazio.place_forget()
        else:
            filtrando = total and (self.var_busca.get() or self.var_status.get() != "Todas"
                                   or self.var_cat.get() != "Todas")
            self.lbl_vazio.configure(text="Nenhuma tarefa com esses filtros." if filtrando
                                     else "Nenhuma tarefa ainda.\nClique em “+ Nova tarefa” (Ctrl+N).")
            self.lbl_vazio.place(relx=0.5, rely=0.45, anchor="center")
        self.btn_desfazer.state(["!disabled"] if self.removidas else ["disabled"])

    def _salvar(self) -> None:
        try:
            self.repo.salvar()
        except OSError as erro:
            messagebox.showerror("Erro ao salvar", f"Não foi possível gravar as tarefas:\n{erro}", parent=self)

    def mensagem(self, texto: str) -> None:
        self.lbl_status.configure(text=texto)
        if self._timer_status:
            self.after_cancel(self._timer_status)
        self._timer_status = self.after(4000, lambda: self.lbl_status.configure(text=""))

    def _selecionada(self) -> Tarefa | None:
        sel = self.arvore.selection()
        if not sel:
            self.mensagem("Selecione uma tarefa primeiro.")
            return None
        return next((t for t in self.repo.tarefas if t.id == sel[0]), None)

    # ---------- ações ----------
    def nova(self) -> None:
        dlg = DialogoTarefa(self, self.repo.categorias())
        if dlg.resultado:
            t = Tarefa(**dlg.resultado)
            self.repo.tarefas.append(t)
            self._salvar()
            self.atualizar()
            if self.arvore.exists(t.id):
                self.arvore.selection_set(t.id)
                self.arvore.see(t.id)
            self.mensagem(f"Tarefa “{t.titulo}” adicionada.")

    def editar(self) -> None:
        t = self._selecionada()
        if not t:
            return
        dlg = DialogoTarefa(self, self.repo.categorias(), t)
        if dlg.resultado:
            for campo, valor in dlg.resultado.items():
                setattr(t, campo, valor)
            self._salvar()
            self.atualizar()
            self.mensagem("Tarefa atualizada.")

    def alternar(self) -> None:
        t = self._selecionada()
        if not t:
            return
        t.alternar()
        self._salvar()
        self.atualizar()
        self.mensagem("Tarefa concluída. Bom trabalho!" if t.concluida else "Tarefa reaberta.")

    def remover(self) -> None:
        t = self._selecionada()
        if not t:
            return
        self.repo.tarefas.remove(t)
        self.removidas = [t]
        self._salvar()
        self.atualizar()
        self.mensagem(f"Tarefa “{t.titulo}” removida. Ctrl+Z desfaz.")

    def limpar_concluidas(self) -> None:
        feitas = [t for t in self.repo.tarefas if t.concluida]
        if not feitas:
            self.mensagem("Não há tarefas concluídas para limpar.")
            return
        if not messagebox.askyesno("Limpar concluídas",
                                   f"Remover {len(feitas)} tarefa(s) concluída(s)?", parent=self):
            return
        self.repo.tarefas = [t for t in self.repo.tarefas if not t.concluida]
        self.removidas = feitas
        self._salvar()
        self.atualizar()
        self.mensagem(f"{len(feitas)} tarefa(s) removida(s). Ctrl+Z desfaz.")

    def desfazer(self) -> None:
        if not self.removidas:
            return
        self.repo.tarefas.extend(self.removidas)
        n = len(self.removidas)
        self.removidas = []
        self._salvar()
        self.atualizar()
        self.mensagem(f"{n} tarefa(s) restaurada(s).")

    def _atalho_desfazer(self, evento) -> None:
        if isinstance(self.focus_get(), (tk.Entry, ttk.Entry, ttk.Combobox)):
            return
        self.desfazer()

    def _menu_contexto(self, evento) -> None:
        iid = self.arvore.identify_row(evento.y)
        if iid:
            self.arvore.selection_set(iid)
            self.menu.tk_popup(evento.x_root, evento.y_root)


def main() -> None:
    if sys.platform == "win32":
        try:  # nitidez em telas com escala (Windows)
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    App().mainloop()


if __name__ == "__main__":
    main()