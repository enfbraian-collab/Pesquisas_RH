
"use strict";


// ==========================================
// CONFIGURACOES
// ==========================================

const dados = JSON.parse(
    document.getElementById(
        "dados-acompanhamento"
    ).textContent
);

const csrfToken = document.querySelector(
    'meta[name="csrf-token"]'
).content;

const idConversa = dados.id_conversa;

const formAcompanhamento = document.getElementById(
    "form-acompanhamento"
);

const formPlano = document.getElementById(
    "form-plano"
);

const mensagem = document.getElementById(
    "mensagem-acompanhamento"
);

const listaPlanos = document.getElementById(
    "lista-planos"
);

let ocupado = false;

let acompanhamentoAlterado = false;

let planoAlterado = false;


// ==========================================
// FUNCOES AUXILIARES
// ==========================================

function criarElemento(tag, classe = "", texto = "") {

    const elemento = document.createElement(tag);

    if (classe) {
        elemento.className = classe;
    }

    elemento.textContent = texto;

    return elemento;
}


function formatarData(valor) {

    if (!valor) {
        return "Não informada";
    }

    const partes = String(valor).match(
        /^(\d{4})-(\d{2})-(\d{2})/
    );

    if (!partes) {
        return String(valor);
    }

    return `${partes[3]}/${partes[2]}/${partes[1]}`;
}


function dataHoje() {

    const hoje = new Date();

    const ano = hoje.getFullYear();

    const mes = String(
        hoje.getMonth() + 1
    ).padStart(2, "0");

    const dia = String(
        hoje.getDate()
    ).padStart(2, "0");

    return `${ano}-${mes}-${dia}`;
}


function formatarDescricao(valor) {

    const descricoes = {

        NAO_INICIADA: "Não iniciada",

        EM_ANDAMENTO: "Em andamento",

        CONCLUIDA: "Concluída",

        CANCELADA: "Cancelada",

        ATRASADA: "Atrasada",

        LIDER: "Líder",

        COLABORADOR: "Colaborador",

        LIDER_E_COLABORADOR: "Líder e colaborador",

        RH: "Recursos Humanos",

        MEDICINA_TRABALHO: "Medicina do Trabalho",

        MEDICINA_TRABALHO_SESMT: "Medicina do Trabalho / SESMT",

        GERENCIA: "Gerência",

        NENHUM: "Nenhum"
    };

    return descricoes[valor] || valor || "Não informado";
}


// ==========================================
// MENSAGENS
// ==========================================

function exibirMensagem(texto, erro = false) {

    mensagem.textContent = texto;

    mensagem.classList.toggle("erro", erro);

    mensagem.hidden = false;

    mensagem.scrollIntoView({

        behavior: "smooth",

        block: "nearest"
    });
}


// ==========================================
// COMUNICACAO COM A API
// ==========================================

async function requisicao(url, metodo = "GET", corpo = null) {

    const opcoes = {

        method: metodo,

        credentials: "same-origin",

        cache: "no-store",

        headers: {
            "Accept": "application/json"
        }
    };

    if (metodo !== "GET") {

        opcoes.headers["Content-Type"] =
            "application/json";

        opcoes.headers["X-CSRFToken"] =
            csrfToken;

        if (corpo !== null) {

            opcoes.body = JSON.stringify(corpo);
        }
    }

    const resposta = await fetch(url, opcoes);

    if (resposta.redirected) {

        throw new Error(
            "Sua sessão pode ter expirado. Entre novamente."
        );
    }

    const tipo = resposta.headers.get(
        "content-type"
    ) || "";

    if (!tipo.includes("application/json")) {

        throw new Error(
            "Resposta inesperada do sistema. Verifique sua sessão."
        );
    }

    const resultado = await resposta.json();

    if (!resposta.ok || !resultado.sucesso) {

        throw new Error(

            resultado.mensagem ||

            "Não foi possível concluir a operação."
        );
    }

    return resultado;
}


// ==========================================
// CONTROLE DE OPERACOES
// ==========================================

async function executarOperacao(operacao) {

    if (ocupado) {
        return;
    }

    ocupado = true;

    mensagem.hidden = true;

    const controles = [

        ...document.querySelectorAll(

            "main button, main input, main select, main textarea"
        )
    ];

    const estados = controles.map(

        controle => controle.disabled
    );

    controles.forEach(controle => {

        controle.disabled = true;
    });

    try {

        await operacao();

    } catch (erro) {

        exibirMensagem(erro.message, true);

    } finally {

        ocupado = false;

        controles.forEach((controle, indice) => {

            controle.disabled = estados[indice];
        });
    }
}


// ==========================================
// CARREGAR ACOMPANHAMENTO EXISTENTE
// ==========================================

document.getElementById("data-conversa").textContent =

    formatarData(dados.data_conversa);


const proximaConversa = document.getElementById(
    "proxima-conversa"
);

proximaConversa.value = dados.proxima_conversa

    ? String(dados.proxima_conversa).slice(0, 10)

    : "";


proximaConversa.min = String(
    dados.data_conversa || dataHoje()
).slice(0, 10);


document.getElementById("prazo").min = dataHoje();


document.querySelectorAll(
    'input[name="sinal_atencao"]'
).forEach(input => {

    input.checked = input.value === dados.sinal_atencao;
});


// ==========================================
// DETECTAR ALTERACOES
// ==========================================

formAcompanhamento.addEventListener("input", () => {

    acompanhamentoAlterado = true;
});


formPlano.addEventListener("input", () => {

    planoAlterado = true;
});


document.getElementById("limpar-sinal")
    .addEventListener("click", () => {

        document.querySelectorAll(
            'input[name="sinal_atencao"]'
        ).forEach(input => {

            input.checked = false;
        });

        acompanhamentoAlterado = true;
    });


// ==========================================
// SALVAR ACOMPANHAMENTO
// ==========================================

formAcompanhamento.addEventListener("submit", evento => {

    evento.preventDefault();

    const sinal = document.querySelector(

        'input[name="sinal_atencao"]:checked'
    );

    const corpo = {

        sinal_atencao: sinal?.value || null,

        proxima_conversa: proximaConversa.value || null
    };

    executarOperacao(async () => {

        await requisicao(

            `/conversas/api/${idConversa}/acompanhamento`,

            "POST",

            corpo
        );

        acompanhamentoAlterado = false;

        exibirMensagem(

            "Acompanhamento salvo com sucesso."
        );
    });
});


// ==========================================
// ATUALIZAR PLANOS A PARTIR DO HISTORICO
// ==========================================

async function atualizarPlanos() {

    const partes = window.location.pathname
        .split("/")
        .filter(Boolean);

    const idColaborador = partes[1];

    if (!/^[1-9]\d*$/.test(idColaborador)) {

        throw new Error(
            "Identificador do colaborador inválido."
        );
    }

    const resultado = await requisicao(

        `/conversas/api/colaboradores/${idColaborador}/historico`
    );

    const registro = resultado.dados.find(item =>

        String(item.id_conversa) === String(idConversa)
    );

    if (!registro) {

        throw new Error(
            "Não foi possível recuperar os planos atualizados."
        );
    }

    dados.planos_acao = registro.planos_acao || [];

    renderizarPlanos();
}


// ==========================================
// CRIAR PLANO DE ACAO
// ==========================================

formPlano.addEventListener("submit", evento => {

    evento.preventDefault();

    const corpo = {

        acao: document.getElementById(
            "acao"
        ).value.trim(),

        responsavel: document.getElementById(
            "responsavel"
        ).value,

        prazo: document.getElementById(
            "prazo"
        ).value,

        encaminhamento: document.getElementById(
            "encaminhamento"
        ).value,

        observacoes: document.getElementById(
            "observacoes"
        ).value.trim() || null
    };

    if (!corpo.acao || !corpo.responsavel || !corpo.prazo) {

        exibirMensagem(

            "Preencha todos os campos obrigatórios.",

            true
        );

        return;
    }

    executarOperacao(async () => {

        await requisicao(

            `/conversas/api/${idConversa}/planos`,

            "POST",

            corpo
        );

        formPlano.reset();

        planoAlterado = false;

        try {

            await atualizarPlanos();

        } catch (erro) {

            exibirMensagem(

                "Plano cadastrado, mas a lista não foi atualizada. Salve outros campos pendentes antes de recarregar a página.",

                true
            );

            return;
        }

        exibirMensagem(

            "Plano de ação cadastrado com sucesso."
        );
    });
});


// ==========================================
// ATUALIZAR STATUS DO PLANO
// ==========================================

function alterarStatus(idPlano, status) {

    let motivo = null;

    if (status === "CANCELADA") {

        motivo = window.prompt(

            "Informe a justificativa para cancelar este plano:"
        );

        if (motivo === null) {
            return;
        }

        motivo = motivo.trim();

        if (!motivo) {

            exibirMensagem(

                "A justificativa é obrigatória.",

                true
            );

            return;
        }

    } else {

        const confirmado = window.confirm(

            `Deseja alterar o status para "${formatarDescricao(status)}"?`
        );

        if (!confirmado) {
            return;
        }
    }

    executarOperacao(async () => {

        await requisicao(

            `/conversas/api/planos/${idPlano}/status`,

            "POST",

            {

                status: status,

                motivo_cancelamento: motivo
            }
        );

        try {

            await atualizarPlanos();

        } catch (erro) {

            exibirMensagem(

                "Status atualizado no banco. Salve os campos pendentes antes de recarregar a página.",

                true
            );

            return;
        }

        exibirMensagem(

            "Status do plano atualizado com sucesso."
        );
    });
}


// ==========================================
// BOTAO DE ACAO
// ==========================================

function criarBotaoPlano(texto, classe, plano, status) {

    const botao = criarElemento(

        "button",

        `btn ${classe}`,

        texto
    );

    botao.type = "button";

    botao.addEventListener("click", () => {

        if (!ocupado) {

            alterarStatus(

                plano.id_plano_acao,

                status
            );
        }
    });

    return botao;
}


// ==========================================
// INDICADORES DOS PLANOS
// ==========================================

function atualizarIndicadores(planos) {

    const pendentes = planos.filter(plano =>

        !["CONCLUIDA", "CANCELADA"].includes(plano.status)
    ).length;

    const andamento = planos.filter(plano =>

        plano.status === "EM_ANDAMENTO"
    ).length;

    const concluidos = planos.filter(plano =>

        plano.status === "CONCLUIDA"
    ).length;

    const atrasados = planos.filter(plano =>

        plano.status === "ATRASADA"
    ).length;

    document.getElementById(
        "planos-pendentes"
    ).textContent = pendentes;

    document.getElementById(
        "planos-andamento"
    ).textContent = andamento;

    document.getElementById(
        "planos-concluidos"
    ).textContent = concluidos;

    document.getElementById(
        "planos-atrasados"
    ).textContent = atrasados;

    document.getElementById(
        "contador-planos"
    ).textContent = `${planos.length} plano(s) registrado(s)`;
}


// ==========================================
// RENDERIZAR PLANOS
// ==========================================

function renderizarPlanos() {

    listaPlanos.replaceChildren();

    const planos = dados.planos_acao || [];

    atualizarIndicadores(planos);

    if (!planos.length) {

        listaPlanos.appendChild(

            criarElemento(

                "p",

                "lista-vazia",

                "Nenhum plano de ação cadastrado nesta conversa."
            )
        );

        return;
    }

    planos.forEach(plano => {

        const card = criarElemento(

            "article",

            "plano-card"
        );

        const cabecalho = criarElemento(

            "div",

            "plano-cabecalho"
        );

        cabecalho.appendChild(

            criarElemento(

                "h3",

                "",

                plano.acao
            )
        );

        cabecalho.appendChild(

            criarElemento(

                "span",

                `plano-status status-${String(plano.status).toLowerCase()}`,

                formatarDescricao(plano.status)
            )
        );

        card.appendChild(cabecalho);

        const detalhes = criarElemento(

            "div",

            "plano-detalhes"
        );

        [

            ["Responsável", formatarDescricao(plano.responsavel)],

            ["Prazo", formatarData(plano.prazo)],

            ["Encaminhamento", formatarDescricao(plano.encaminhamento)]

        ].forEach(([titulo, valor]) => {

            const bloco = criarElemento("div");

            bloco.appendChild(

                criarElemento("small", "", titulo)
            );

            bloco.appendChild(

                criarElemento("strong", "", valor)
            );

            detalhes.appendChild(bloco);
        });

        card.appendChild(detalhes);

        if (Number(plano.dias_atraso) > 0) {

            card.appendChild(

                criarElemento(

                    "p",

                    "texto-atraso",

                    `${plano.dias_atraso} dia(s) de atraso`
                )
            );
        }

        if (plano.observacoes) {

            card.appendChild(

                criarElemento(

                    "p",

                    "plano-observacoes",

                    plano.observacoes
                )
            );
        }

        const acoes = criarElemento(

            "div",

            "plano-acoes"
        );

        const encerrado = [

            "CONCLUIDA",

            "CANCELADA"

        ].includes(plano.status);

        if (!encerrado) {

            if (plano.status === "NAO_INICIADA") {

                acoes.appendChild(

                    criarBotaoPlano(

                        "Iniciar ação",

                        "btn-secondary",

                        plano,

                        "EM_ANDAMENTO"
                    )
                );
            }

            acoes.appendChild(

                criarBotaoPlano(

                    "Concluir ação",

                    "btn-primary",

                    plano,

                    "CONCLUIDA"
                )
            );

            acoes.appendChild(

                criarBotaoPlano(

                    "Cancelar",

                    "btn-danger-outline",

                    plano,

                    "CANCELADA"
                )
            );
        }

        card.appendChild(acoes);

        listaPlanos.appendChild(card);
    });
}


// ==========================================
// PROTEGER ALTERACOES NAO SALVAS
// ==========================================

document.getElementById("voltar-equipe")
    .addEventListener("click", evento => {

        if (ocupado) {

            evento.preventDefault();
        }
    });


window.addEventListener("beforeunload", evento => {

    if (acompanhamentoAlterado || planoAlterado || ocupado) {

        evento.preventDefault();

        evento.returnValue = "";
    }
});


// ==========================================
// INICIALIZACAO
// ==========================================

renderizarPlanos();
