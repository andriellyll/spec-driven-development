// Interface da Biblioteca — JavaScript puro, sem build.
// Toda regra de negócio está no servidor; aqui só exibimos e chamamos a API.

const CORES = ["#2f5d50", "#8c2f39", "#3d5a80", "#b7791f", "#5b4b8a", "#a0522d", "#33658a", "#6a7f3b", "#7a3e65", "#1f6f78"];
const $ = (sel) => document.querySelector(sel);
let estado = null;

// ------------------------------------------------------------------ API
async function api(metodo, caminho, corpo) {
  const resp = await fetch(caminho, {
    method: metodo,
    headers: { "Content-Type": "application/json" },
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  const dados = await resp.json();
  if (!resp.ok) throw new Error(dados.erro || "Erro inesperado.");
  return dados;
}

async function recarregar() {
  estado = await api("GET", "/api/estado");
  renderizar();
}

// ------------------------------------------------------------------ utilidades
const corDe = (texto) => CORES[[...texto].reduce((h, c) => (h * 31 + c.charCodeAt(0)) >>> 0, 7) % CORES.length];
const dataBR = (iso) => iso ? iso.split("-").reverse().join("/") : "—";
const escapar = (t) => String(t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const iniciais = (nome) => nome.split(/\s+/).filter(Boolean).slice(0, 2).map((p) => p[0].toUpperCase()).join("");

function situacao(e) {
  if (!e.ativo) return { classe: "neutro", texto: `Devolvido ${dataBR(e.data_devolucao)}` };
  if (e.data_prevista < estado.hoje) return { classe: "ruim", texto: "Atrasado" };
  if (e.data_prevista === estado.hoje) return { classe: "atencao", texto: "Vence hoje" };
  return { classe: "ok", texto: "Em dia" };
}

function avisar(texto, erro = false) {
  const el = document.createElement("div");
  el.className = "aviso" + (erro ? " erro" : "");
  el.textContent = texto;
  $("#avisos").append(el);
  setTimeout(() => el.remove(), 4000);
}

// ------------------------------------------------------------------ renderização
function renderizar() {
  renderizarRelogio();
  renderizarIndicadores();
  renderizarEstante();
  renderizarEmprestimos();
  renderizarMembros();
}

function renderizarRelogio() {
  $("#campo-hoje").value = estado.hoje;
  $("#voltar-hoje").hidden = !estado.data_simulada;
  $("#aviso-simulacao").hidden = !estado.data_simulada;
  $("#data-simulada").textContent = dataBR(estado.hoje);
}

function renderizarIndicadores() {
  const ativos = estado.emprestimos.filter((e) => e.ativo);
  const atrasados = ativos.filter((e) => e.data_prevista < estado.hoje);
  const exemplares = estado.livros.reduce((s, l) => s + l.exemplares, 0);
  const disponiveis = estado.livros.reduce((s, l) => s + l.disponiveis, 0);
  const itens = [
    [estado.livros.length, "títulos no acervo"],
    [`${disponiveis}/${exemplares}`, "exemplares disponíveis"],
    [ativos.length, "empréstimos ativos"],
    [atrasados.length, "empréstimos atrasados", atrasados.length > 0],
  ];
  $("#indicadores").innerHTML = itens.map(([valor, rotulo, alerta]) =>
    `<div class="indicador${alerta ? " alerta" : ""}"><div class="valor">${valor}</div><div class="rotulo">${rotulo}</div></div>`
  ).join("");
}

function renderizarEstante() {
  const termo = $("#busca").value.trim().toLowerCase();
  const livros = estado.livros.filter((l) => !termo || l.titulo.toLowerCase().includes(termo) || l.autor.toLowerCase().includes(termo));
  $("#estante").innerHTML = livros.length ? livros.map((l) => {
    const selo = l.disponiveis === 0 ? ["ruim", "Indisponível"]
      : l.disponiveis < l.exemplares ? ["atencao", `${l.disponiveis} de ${l.exemplares} disponíveis`]
      : ["ok", `${l.disponiveis} de ${l.exemplares} disponíveis`];
    return `<article class="livro">
      <div class="capa${l.disponiveis === 0 ? " esgotado" : ""}" style="--cor:${corDe(l.titulo)}">
        <span class="ano">${l.ano}</span>
        <div class="titulo">${escapar(l.titulo)}</div>
        <div class="autor">${escapar(l.autor)}</div>
      </div>
      <div class="livro-rodape">
        <span class="selo ${selo[0]}">${selo[1]}</span>
        <button class="botao pequeno secundario" data-emprestar="${l.id}" ${l.disponiveis === 0 ? "disabled" : ""}>Emprestar</button>
      </div>
    </article>`;
  }).join("") : `<div class="vazio">Nenhum livro encontrado.</div>`;
}

function renderizarEmprestimos() {
  const todos = $("#mostrar-devolvidos").checked;
  const lista = estado.emprestimos
    .filter((e) => todos || e.ativo)
    .sort((a, b) => (b.ativo - a.ativo) || a.data_prevista.localeCompare(b.data_prevista));
  $("#lista-emprestimos").innerHTML = lista.length ? lista.map((e) => {
    const s = situacao(e);
    return `<tr class="${e.ativo ? "" : "devolvido"}">
      <td>${e.id}</td>
      <td class="titulo-livro">${escapar(e.livro_titulo)}</td>
      <td>${escapar(e.membro_nome)}</td>
      <td>${dataBR(e.data_emprestimo)}</td>
      <td>${dataBR(e.data_prevista)}</td>
      <td><span class="selo ${s.classe}">${s.texto}</span></td>
      <td>${e.ativo ? `<button class="botao pequeno" data-devolver="${e.id}">Devolver</button>` : ""}</td>
    </tr>`;
  }).join("") : `<tr><td colspan="7" class="vazio">Nenhum empréstimo ativo.</td></tr>`;
}

function renderizarMembros() {
  $("#lista-membros").innerHTML = estado.membros.map((m) => `
    <div class="membro">
      <div class="avatar" style="--cor:${corDe(m.nome)}">${iniciais(m.nome)}</div>
      <div>
        <div class="nome">${escapar(m.nome)}</div>
        <div class="email">${escapar(m.email)}</div>
        <div class="email">${m.emprestimos_ativos} empréstimo(s) ativo(s)</div>
      </div>
    </div>`).join("") || `<div class="vazio">Nenhum membro cadastrado.</div>`;
}

function prepararDialogoEmprestimo(livroId) {
  const form = $("#dialogo-emprestimo form");
  form.livro_id.innerHTML = estado.livros
    .map((l) => `<option value="${l.id}" ${l.disponiveis === 0 ? "disabled" : ""}>${escapar(l.titulo)}${l.disponiveis === 0 ? " (indisponível)" : ""}</option>`).join("");
  form.membro_id.innerHTML = estado.membros.map((m) => `<option value="${m.id}">${escapar(m.nome)}</option>`).join("");
  if (livroId) form.livro_id.value = livroId;
  const limite = new Date(estado.hoje + "T12:00:00");
  limite.setDate(limite.getDate() + estado.prazo_dias);
  $("#dica-prazo").textContent = `Prazo de ${estado.prazo_dias} dias — devolução até ${limite.toLocaleDateString("pt-BR")}.`;
}

// ------------------------------------------------------------------ eventos
function abrirAba(nome) {
  if (!$(`#aba-${nome}`)) return;
  document.querySelectorAll(".abas button").forEach((b) => b.setAttribute("aria-selected", b.dataset.aba === nome));
  document.querySelectorAll(".painel").forEach((p) => (p.hidden = p.id !== `aba-${nome}`));
}
document.querySelectorAll(".abas button").forEach((botao) => botao.addEventListener("click", () => {
  history.replaceState(null, "", "#" + botao.dataset.aba);
  abrirAba(botao.dataset.aba);
}));
abrirAba(location.hash.slice(1) || "acervo");

$("#busca").addEventListener("input", renderizarEstante);
$("#mostrar-devolvidos").addEventListener("change", renderizarEmprestimos);

$("#campo-hoje").addEventListener("change", async (ev) => {
  try { await api("PUT", "/api/hoje", { hoje: ev.target.value || null }); await recarregar(); }
  catch (erro) { avisar(erro.message, true); }
});
$("#voltar-hoje").addEventListener("click", async () => { await api("PUT", "/api/hoje", { hoje: null }); await recarregar(); });

document.addEventListener("click", async (ev) => {
  const alvo = ev.target.closest("[data-abrir], [data-emprestar], [data-devolver]");
  if (!alvo) return;
  if (alvo.dataset.abrir) {
    if (alvo.dataset.abrir === "dialogo-emprestimo") prepararDialogoEmprestimo();
    $("#" + alvo.dataset.abrir).showModal();
  } else if (alvo.dataset.emprestar) {
    prepararDialogoEmprestimo(alvo.dataset.emprestar);
    $("#dialogo-emprestimo").showModal();
  } else if (alvo.dataset.devolver) {
    try {
      const e = await api("POST", `/api/emprestimos/${alvo.dataset.devolver}/devolver`);
      avisar(`“${e.livro_titulo}” devolvido.`);
      await recarregar();
    } catch (erro) { avisar(erro.message, true); }
  }
});

const ACOES = {
  livro: (d) => api("POST", "/api/livros", d).then((l) => `Livro “${l.titulo}” cadastrado.`),
  membro: (d) => api("POST", "/api/membros", d).then((m) => `${m.nome} agora é membro.`),
  emprestimo: (d) => api("POST", "/api/emprestimos", d).then((e) => `“${e.livro_titulo}” emprestado — devolver até ${dataBR(e.data_prevista)}.`),
};

document.querySelectorAll("dialog form").forEach((form) => form.addEventListener("submit", async (ev) => {
  if (ev.submitter?.value === "cancelar") return;
  ev.preventDefault();
  try {
    const mensagem = await ACOES[form.dataset.acao](Object.fromEntries(new FormData(form)));
    form.closest("dialog").close();
    form.reset();
    avisar(mensagem);
    await recarregar();
  } catch (erro) { avisar(erro.message, true); }
}));

recarregar().catch((erro) => avisar("Não foi possível carregar: " + erro.message, true));
