
"use strict";

const csrfToken = document
    .querySelector('meta[name="csrf-token"]')
    .content;

const busca = document.getElementById("busca");
const campanha = document.getElementById("campanha");
const mensagem = document.getElementById("mensagem");

const modal = document.getElementById("modal-conversa");
const modalTitulo = document.getElementById("modal-titulo");
const modalConteudo = document.getElementById("modal-conteudo");


// ==========================================
// NORMALIZACAO DE TEXTO
// ==========================================

function normalizar(texto) {

    return String(texto || "")
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .toLowerCase()
        .trim();
}


// ==========================================
// BUSCA DE COLABORADORES
// ==========================================

busca.addEventListener("input", () => {

    const termo = normalizar(busca.value);

    let visiveis = 0;

    document.querySelectorAll(".colaborador").forEach(linha => {

        const corresponde = normalizar(
            linha.dataset.busca
        ).includes(termo);

        linha.hidden = !corresponde;

        if (corresponde) {
            visiveis++;
        }
    });

    document.getElementById("sem-resultados").hidden =
        visiveis > 0 || !termo;
});


// ==========================================
// MENSAGENS DO SISTEMA
// ==========================================

function exibirMensagem(texto, erro = false) {

    mensagem.textContent = texto;

    mensagem.classList.toggle("erro", erro);

    mensagem.hidden = false;
}


// ==========================================
// COMUNICACAO COM A API
// ==========================================

async function requisicao(url, metodo = "GET", dados = null) {

    const opcoes = {

        method: metodo,

        credentials: "same-origin",

        cache: "no-store",

        headers: {
            "Accept": "application/json"
        }
    };

    if (metodo !== "GET") {

        opcoes.headers["Content-Type"] = "application/json";

        opcoes.headers["X-CSRFToken"] = csrfToken;

        if (dados !== null) {

            opcoes.body = JSON.stringify(dados);
        }
    }

    const resposta = await fetch(url, opcoes);

    if (resposta.redirected) {

        throw new Error(
            "Sua sessão pode ter expirado. Atualize a página."
        );
    }

    const tipo = resposta.headers.get("content-type") || "";

    if (!tipo.includes("application/json")) {

        throw new Error(
            "Resposta inesperada do sistema."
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
// ELEMENTOS DINAMICOS
// ==========================================

function adicionarTexto(elemento, tag, texto) {

    const item = document.createElement(tag);

    item.textContent = texto;

    elemento.appendChild(item);

    return item;
}


// ==========================================
// FORMATACAO DE DATA
// ==========================================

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


// ==========================================
// FORMATACAO DE STATUS
// ==========================================

function formatarStatus(status) {

    const descricoes = {

        PENDENTE: "Pendente",

        EM_ANDAMENTO: "Em andamento",

        FINALIZADA: "Finalizada",

        CANCELADA: "Cancelada",

        NAO_INICIADA: "Não iniciada",

        CONCLUIDA: "Concluída",

        CANCELADO: "Cancelado",

        ATRASADA: "Atrasada",

        BAIXO: "Baixo",

        MODERADO: "Moderado",

        ALTO: "Alto"
    };

    return descricoes[status] || status || "Não informado";
}


// ==========================================
// MODAL DE HISTORICO
// ==========================================

function abrirModal(titulo) {

    modalTitulo.textContent = titulo;

    modalConteudo.replaceChildren();

    if (!modal.open) {

        modal.showModal();
    }
}


// ==========================================
// DIRECIONAMENTO PARA O QUESTIONARIO
// ==========================================

function carregarConversa(idConversa) {

    const id = String(idConversa || "");

    if (!/^[1-9]\d*$/.test(id)) {

        throw new Error(
            "Identificador da conversa inválido."
        );
    }

    window.location.assign(
        `/conversas/${id}/questionario`
    );
}


// ==========================================
// INICIAR OU CONTINUAR CONVERSA
// ==========================================

async function iniciarConversa(botao) {

    // Continuar uma conversa existente

    if (botao.dataset.conversa) {

        carregarConversa(
            botao.dataset.conversa
        );

        return;
    }

    // Validar campanha

    if (!campanha.value) {

        throw new Error(
            "Selecione uma campanha ativa."
        );
    }

    const confirmado = window.confirm(

        "Deseja iniciar uma nova conversa com este colaborador?"
    );

    if (!confirmado) {

        return;
    }

    // Criar conversa no banco

    const resultado = await requisicao(

        "/conversas/api/iniciar",

        "POST",

        {
            id_campanha: campanha.value,

            id_colaborador: botao.dataset.colaborador
        }
    );

    botao.dataset.conversa = String(
        resultado.id_conversa
    );

    botao.textContent = "Continuar";

    // Abrir a página exclusiva do questionário

    carregarConversa(
        resultado.id_conversa
    );
}


// ==========================================
// CONSULTAR HISTORICO INDIVIDUAL
// ==========================================

async function consultarHistorico(idColaborador) {

    const resultado = await requisicao(

        `/conversas/api/colaboradores/${idColaborador}/historico`
    );

    abrirModal("Histórico individual");

    const registros = resultado.dados;

    if (!Array.isArray(registros) || !registros.length) {

        adicionarTexto(

            modalConteudo,

            "p",

            "Nenhuma conversa registrada."
        );

        return;
    }

    registros.forEach(registro => {

        const card = document.createElement("article");

        card.className = "history-card";

        adicionarTexto(

            card,

            "h3",

            registro.campanha || "Conversa Individual"
        );

        adicionarTexto(

            card,

            "p",

            `Data: ${formatarData(registro.data_conversa)}`
        );

        adicionarTexto(

            card,

            "p",

            `Situação: ${formatarStatus(registro.status)}`
        );

        adicionarTexto(

            card,

            "p",

            `Sinal de atenção: ${formatarStatus(registro.sinal_atencao)}`
        );

        adicionarTexto(

            card,

            "p",

            `Próxima conversa: ${formatarData(registro.proxima_conversa)}`
        );

        adicionarTexto(

            card,

            "p",

            `Respostas: ${registro.respondidas ?? 0} de ${registro.total_perguntas ?? 0}`
        );

        const planos = registro.planos_acao || [];

        adicionarTexto(

            card,

            "strong",

            `Planos de ação: ${planos.length}`
        );

        planos.forEach(plano => {

            const blocoPlano = document.createElement("div");

            blocoPlano.className = "history-plan";

            adicionarTexto(

                blocoPlano,

                "p",

                plano.acao
            );

            adicionarTexto(

                blocoPlano,

                "small",

                `Status: ${formatarStatus(plano.status)}`
            );

            adicionarTexto(

                blocoPlano,

                "p",

                `Prazo: ${formatarData(plano.prazo)}`
            );

            card.appendChild(blocoPlano);
        });

                // Acesso ao acompanhamento e planos de ação

        if (
            ["FINALIZADA", "EM_ANDAMENTO"].includes(
                registro.status
            )
        ) {

            const botaoAcompanhamento =
                criarBotaoAcompanhamento(
                    idColaborador,
                    registro.id_conversa
                );

            card.appendChild(botaoAcompanhamento);
        }

        modalConteudo.appendChild(card);
    });
}


// ==========================================
// EVENTOS DOS BOTOES
// ==========================================

let operacaoEmAndamento = false;

document.addEventListener("click", async evento => {

    const botao = evento.target.closest(
        "button[data-acao]"
    );

    if (
        !botao ||
        botao.disabled ||
        operacaoEmAndamento
    ) {

        return;
    }

    operacaoEmAndamento = true;

    botao.disabled = true;

    mensagem.hidden = true;

    try {

        if (botao.dataset.acao === "iniciar") {

            await iniciarConversa(botao);

        } else if (botao.dataset.acao === "historico") {

            await consultarHistorico(
                botao.dataset.colaborador
            );
        }

    } catch (erro) {

        exibirMensagem(
            erro.message,
            true
        );

    } finally {

        botao.disabled = false;

        operacaoEmAndamento = false;
    }
});


// ==========================================
// FECHAR MODAL
// ==========================================

document.getElementById("fechar-modal")
    .addEventListener("click", () => {

        modal.close();
    });


// ==========================================
// ATUALIZAR DASHBOARD AO RETORNAR
// ==========================================

window.addEventListener("pageshow", evento => {

    const navegacao = performance
        .getEntriesByType("navigation")[0];

    if (
        evento.persisted ||
        navegacao?.type === "back_forward"
    ) {

        window.location.reload();
    }
});
function criarBotaoAcompanhamento(
    idColaborador,
    idConversa
) {

    const botao = document.createElement("button");

    botao.type = "button";

    botao.className = "btn btn-primary";

    botao.textContent = "Acompanhar planos de ação";

    botao.style.marginTop = "12px";

    botao.addEventListener("click", () => {

        const colaborador = String(idColaborador);

        const conversa = String(idConversa);

        if (
            !/^[1-9]\d*$/.test(colaborador) ||
            !/^[1-9]\d*$/.test(conversa)
        ) {

            exibirMensagem(
                "Identificador inválido.",
                true
            );

            return;
        }

        window.location.assign(

            `/conversas/${colaborador}/acompanhamento/${conversa}`
        );
    });

    return botao;
}