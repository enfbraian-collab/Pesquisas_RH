
"use strict";


// ==========================================
// CONFIGURACOES INICIAIS
// ==========================================

const dados = JSON.parse(

    document.getElementById(
        "dados-questionario"
    ).textContent
);

const csrfToken = document.querySelector(

    'meta[name="csrf-token"]'

).content;

const idConversa = dados.id_conversa;

const perguntas = dados.perguntas;

const porTela = Number(dados.por_tela) || 3;

const totalPerguntas = perguntas.length;

const totalPaginas = Math.max(

    1,

    Math.ceil(totalPerguntas / porTela)
);

let paginaAtual = Math.min(

    totalPaginas,

    Math.max(1, Number(dados.pagina) || 1)
);

let ocupado = false;

let revisando = false;

let finalizado = false;

const respostas = new Map();

const pendentes = new Set();


// ==========================================
// ELEMENTOS DA INTERFACE
// ==========================================

const containerPerguntas =
    document.getElementById("perguntas");

const tituloPagina =
    document.getElementById("titulo-pagina");

const contadorRespostas =
    document.getElementById("contador-respostas");

const percentualProgresso =
    document.getElementById("percentual-progresso");

const progresso =
    document.getElementById("progresso");

const etapas =
    document.getElementById("etapas");

const mensagem =
    document.getElementById("mensagem-questionario");

const statusSalvamento =
    document.getElementById("status-salvamento");

const btnVoltar =
    document.getElementById("btn-voltar");

const btnAvancar =
    document.getElementById("btn-avancar");

const btnSalvarSair =
    document.getElementById("btn-salvar-sair");


// ==========================================
// RECUPERAR RESPOSTAS EXISTENTES
// ==========================================

perguntas.forEach(pergunta => {

    respostas.set(

        String(pergunta.id),

        pergunta.resposta ?? null
    );
});


// ==========================================
// FUNCOES AUXILIARES
// ==========================================

function criarElemento(tag, classe = "", texto = "") {

    const elemento = document.createElement(tag);

    if (classe) {

        elemento.className = classe;
    }

    if (texto) {

        elemento.textContent = texto;
    }

    return elemento;
}


function exibirMensagem(texto, erro = false) {

    mensagem.textContent = texto;

    mensagem.classList.toggle("erro", erro);

    mensagem.hidden = false;
}


function limparMensagem() {

    mensagem.hidden = true;

    mensagem.textContent = "";
}


function formatarData(valor) {

    if (!valor) {
        return "—";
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
// TEMPO DE CASA
// ==========================================

function calcularTempoCasa(dataAdmissao) {

    if (!dataAdmissao) {
        return "—";
    }

    const partes = String(dataAdmissao).match(
        /^(\d{4})-(\d{2})-(\d{2})/
    );

    if (!partes) {
        return "—";
    }

    const admissao = new Date(

        Number(partes[1]),

        Number(partes[2]) - 1,

        Number(partes[3])
    );

    const hoje = new Date();

    let meses =

        (hoje.getFullYear() - admissao.getFullYear()) * 12

        + hoje.getMonth()

        - admissao.getMonth();

    if (hoje.getDate() < admissao.getDate()) {

        meses--;
    }

    meses = Math.max(0, meses);

    const anos = Math.floor(meses / 12);

    const restantes = meses % 12;

    return `${anos} ano(s) e ${restantes} mês(es)`;
}


document.getElementById("data-admissao").textContent =

    formatarData(dados.colaborador.data_admissao);


document.getElementById("tempo-casa").textContent =

    calcularTempoCasa(dados.colaborador.data_admissao);


// ==========================================
// COMUNICACAO COM O BACKEND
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

        opcoes.headers["Content-Type"] = "application/json";

        opcoes.headers["X-CSRFToken"] = csrfToken;

        if (corpo !== null) {

            opcoes.body = JSON.stringify(corpo);
        }
    }

    const resposta = await fetch(url, opcoes);

    if (resposta.redirected) {

        throw new Error(

            "Sua sessão expirou. Entre novamente em outra aba antes de tentar salvar."
        );
    }

    const tipo = resposta.headers.get("content-type") || "";

    if (!tipo.includes("application/json")) {

        throw new Error(

            "Não foi possível concluir a operação. Verifique sua sessão."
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
// CONTROLE DAS RESPOSTAS
// ==========================================

function possuiResposta(valor) {

    if (valor === null || valor === undefined) {

        return false;
    }

    if (Array.isArray(valor)) {

        return valor.length > 0;
    }

    if (typeof valor === "string") {

        return valor.trim().length > 0;
    }

    return true;
}


function atualizarResposta(idPergunta, valor) {

    const id = String(idPergunta);

    const anterior = respostas.get(id);

    if (JSON.stringify(anterior) === JSON.stringify(valor)) {

        return;
    }

    respostas.set(id, valor);

    pendentes.add(id);

    statusSalvamento.textContent =

        "Existem alterações ainda não salvas.";

    atualizarProgresso();
}


// ==========================================
// PROGRESSO DO QUESTIONARIO
// ==========================================

function atualizarProgresso() {

    const respondidas = perguntas.filter(

        pergunta => possuiResposta(

            respostas.get(String(pergunta.id))
        )
    ).length;

    const percentual = totalPerguntas

        ? Math.round(respondidas / totalPerguntas * 100)

        : 0;

    contadorRespostas.textContent =

        `${respondidas} de ${totalPerguntas} perguntas respondidas`;

    percentualProgresso.textContent =

        `${percentual}%`;

    progresso.value = percentual;

    etapas.replaceChildren();

    for (let numero = 1; numero <= totalPaginas; numero++) {

        const item = criarElemento(

            "div",

            "etapa-questionario",

            String(numero)
        );

        if (numero < paginaAtual || revisando) {

            item.classList.add("visitada");
        }

        if (numero === paginaAtual && !revisando) {

            item.classList.add("atual");
        }

        etapas.appendChild(item);
    }
}


// ==========================================
// PERGUNTAS ABERTAS
// ==========================================

function renderizarTexto(pergunta, bloco) {

    const id = String(pergunta.id);

    const config = pergunta.config || {};

    const campo = criarElemento(

        "textarea",

        "campo-resposta"
    );

    campo.id = `pergunta-${id}`;

    campo.rows = 4;

    campo.maxLength = Number(

        config.maximo_caracteres || 4000
    );

    campo.placeholder =

        config.placeholder ||

        "Registre a resposta do colaborador...";

    campo.value = respostas.get(id) || "";

    campo.setAttribute(

        "aria-label",

        pergunta.enunciado
    );

    const contador = criarElemento(

        "small",

        "contador-caracteres",

        `${campo.value.length} / ${campo.maxLength}`
    );

    campo.addEventListener("input", () => {

        const valor = campo.value;

        atualizarResposta(

            id,

            valor.trim() ? valor : null
        );

        contador.textContent =

            `${valor.length} / ${campo.maxLength}`;
    });

    bloco.appendChild(campo);

    bloco.appendChild(contador);
}


// ==========================================
// PERGUNTAS DE SELECAO
// ==========================================

function renderizarSelecao(pergunta, bloco) {

    const id = String(pergunta.id);

    const multipla =

        pergunta.tipo === "SELECAO_MULTIPLA";

    const opcoes = pergunta.opcoes || [];

    const maximo = Number(

        pergunta.config?.maximo_selecoes ||

        (multipla ? opcoes.length : 1)
    );

    const grupo = criarElemento(

        "div",

        "grupo-opcoes"
    );

    grupo.setAttribute("role", "group");

    grupo.setAttribute(

        "aria-label",

        pergunta.enunciado
    );

    function sincronizarOpcoes() {

        const selecionadas = respostas.get(id) || [];

        grupo.querySelectorAll("input").forEach(input => {

            input.checked = selecionadas.includes(

                input.value
            );

            input.closest("label").classList.toggle(

                "selecionada",

                input.checked
            );
        });
    }

    opcoes.forEach(opcao => {

        const label = criarElemento(

            "label",

            "opcao-resposta"
        );

        const input = document.createElement("input");

        input.type = multipla ? "checkbox" : "radio";

        input.name = `pergunta-${id}`;

        input.value = String(opcao.id);

        input.addEventListener("change", () => {

            limparMensagem();

            let selecionadas = [

                ...(respostas.get(id) || [])
            ];

            if (!multipla) {

                selecionadas = [input.value];

            } else if (input.checked) {

                if (opcao.exclusiva) {

                    selecionadas = [input.value];

                } else {

                    const exclusivas = opcoes

                        .filter(item => item.exclusiva)

                        .map(item => String(item.id));

                    selecionadas = selecionadas.filter(

                        valor => !exclusivas.includes(valor)
                    );

                    if (!selecionadas.includes(input.value)) {

                        selecionadas.push(input.value);
                    }
                }

                if (selecionadas.length > maximo) {

                    exibirMensagem(

                        `Selecione no máximo ${maximo} alternativa(s).`,

                        true
                    );

                    sincronizarOpcoes();

                    return;
                }

            } else {

                selecionadas = selecionadas.filter(

                    valor => valor !== input.value
                );
            }

            atualizarResposta(

                id,

                selecionadas.length ? selecionadas : null
            );

            sincronizarOpcoes();
        });

        label.appendChild(input);

        label.appendChild(

            criarElemento("span", "", opcao.descricao)
        );

        grupo.appendChild(label);
    });

    bloco.appendChild(grupo);

    if (!pergunta.obrigatoria) {

        const limpar = criarElemento(

            "button",

            "btn btn-secondary limpar-resposta",

            "Limpar resposta"
        );

        limpar.type = "button";

        limpar.addEventListener("click", () => {

            atualizarResposta(id, null);

            sincronizarOpcoes();
        });

        bloco.appendChild(limpar);
    }

    sincronizarOpcoes();
}


// ==========================================
// RENDERIZAR PERGUNTA
// ==========================================

function renderizarPergunta(pergunta) {

    const bloco = criarElemento(

        "article",

        "bloco-pergunta"
    );

    bloco.dataset.pergunta = String(pergunta.id);

    const titulo = criarElemento(

        "h3",

        "enunciado-pergunta",

        `${pergunta.numero}. ${pergunta.enunciado}`
    );

    if (pergunta.obrigatoria) {

        titulo.appendChild(

            criarElemento(

                "span",

                "obrigatoria",

                " *"
            )
        );
    }

    bloco.appendChild(titulo);

    if (pergunta.apoio) {

        bloco.appendChild(

            criarElemento(

                "p",

                "apoio-pergunta",

                pergunta.apoio
            )
        );
    }

    switch (pergunta.tipo) {

        case "TEXTO_LIVRE":

            renderizarTexto(pergunta, bloco);

            break;

        case "SELECAO_UNICA":

        case "SELECAO_MULTIPLA":

        case "LISTA_SELECAO":

            renderizarSelecao(pergunta, bloco);

            break;

        default:

            bloco.appendChild(

                criarElemento(

                    "p",

                    "",

                    "Tipo de pergunta não suportado nesta versão."
                )
            );
    }

    return bloco;
}


// ==========================================
// PERGUNTAS DA PAGINA ATUAL
// ==========================================

function perguntasDaPagina() {

    const inicio = (paginaAtual - 1) * porTela;

    return perguntas.slice(

        inicio,

        inicio + porTela
    );
}


// ==========================================
// RENDERIZAR PAGINA
// ==========================================

function renderizarPagina() {

    revisando = false;

    containerPerguntas.replaceChildren();

    tituloPagina.textContent =

        `Página ${paginaAtual} de ${totalPaginas}`;

    let ultimoBloco = null;

    perguntasDaPagina().forEach(pergunta => {

        if (pergunta.bloco !== ultimoBloco) {

            containerPerguntas.appendChild(

                criarElemento(

                    "h2",

                    "titulo-bloco",

                    pergunta.bloco || "Conversa Individual"
                )
            );

            ultimoBloco = pergunta.bloco;
        }

        containerPerguntas.appendChild(

            renderizarPergunta(pergunta)
        );
    });

    btnVoltar.disabled = paginaAtual === 1;

    btnAvancar.textContent =

        paginaAtual === totalPaginas

            ? "Revisar conversa"

            : "Avançar";

    atualizarProgresso();
}


// ==========================================
// VALIDAR PERGUNTAS OBRIGATORIAS
// ==========================================

function validarPerguntas(lista) {

    return lista.find(pergunta =>

        pergunta.obrigatoria &&

        !possuiResposta(

            respostas.get(String(pergunta.id))
        )
    );
}


function validarResposta(pergunta) {

    const valor = respostas.get(String(pergunta.id));

    if (!possuiResposta(valor)) {

        return;
    }

    const config = pergunta.config || {};

    if (typeof valor === "string") {

        const tamanho = valor.trim().length;

        const minimo = Number(

            config.minimo_caracteres || 1
        );

        const maximo = Number(

            config.maximo_caracteres || 4000
        );

        if (tamanho < minimo || tamanho > maximo) {

            throw new Error(

                `Verifique o tamanho da resposta da pergunta ${pergunta.numero}.`
            );
        }
    }

    if (Array.isArray(valor)) {

        const minimo = Number(

            config.minimo_selecoes || 1
        );

        const maximo = Number(

            config.maximo_selecoes ||

            pergunta.opcoes?.length ||

            1
        );

        if (valor.length < minimo || valor.length > maximo) {

            throw new Error(

                `Verifique as alternativas da pergunta ${pergunta.numero}.`
            );
        }
    }
}


// ==========================================
// SALVAR RESPOSTAS NO BANCO
// ==========================================

async function salvarPendentes() {

    if (!pendentes.size) {

        statusSalvamento.textContent =

            "Todas as alterações estão salvas.";

        return;
    }

    statusSalvamento.textContent =

        "Salvando respostas...";

    const ids = [...pendentes];

    // Validar antes de iniciar as gravações

    ids.forEach(id => {

        const pergunta = perguntas.find(

            item => String(item.id) === id
        );

        if (pergunta) {

            validarResposta(pergunta);
        }
    });

    // Gravação sequencial para evitar concorrência

    for (const id of ids) {

        const valor = respostas.get(id);

        await requisicao(

            `/conversas/api/${idConversa}/respostas`,

            "POST",

            {
                id_pergunta: id,

                valor: valor
            }
        );

        pendentes.delete(id);
    }

    statusSalvamento.textContent =

        "Todas as alterações estão salvas.";
}


// ==========================================
// NAVEGACAO ENTRE PAGINAS
// ==========================================

async function navegar(destino) {

    if (destino < 1 || destino > totalPaginas) {

        return;
    }

    await salvarPendentes();

    const resultado = await requisicao(

        `/conversas/api/${idConversa}/navegar`,

        "POST",

        {
            pagina: destino
        }
    );

    paginaAtual = Number(resultado.pagina);

    renderizarPagina();

    containerPerguntas.scrollIntoView({

        behavior: "smooth",

        block: "start"
    });
}


// ==========================================
// FORMATAR RESPOSTAS PARA REVISAO
// ==========================================

function respostaDescritiva(pergunta) {

    const valor = respostas.get(

        String(pergunta.id)
    );

    if (!possuiResposta(valor)) {

        return "Não respondida";
    }

    if (Array.isArray(valor)) {

        return valor.map(id => {

            const opcao = (pergunta.opcoes || []).find(

                item => String(item.id) === String(id)
            );

            return opcao?.descricao || "Alternativa indisponível";

        }).join("; ");
    }

    return String(valor);
}


// ==========================================
// REVISAO FINAL
// ==========================================

function renderizarRevisao() {

    revisando = true;

    containerPerguntas.replaceChildren();

    tituloPagina.textContent =

        "Revisão da conversa";

    containerPerguntas.appendChild(

        criarElemento(

            "h2",

            "titulo-bloco",

            "Confira as respostas registradas"
        )
    );

    containerPerguntas.appendChild(

        criarElemento(

            "p",

            "",

            "Após finalizar, as respostas não poderão ser alteradas."
        )
    );

    perguntas.forEach((pergunta, indice) => {

        const bloco = criarElemento(

            "article",

            "bloco-revisao"
        );

        bloco.appendChild(

            criarElemento(

                "h3",

                "",

                `${pergunta.numero}. ${pergunta.enunciado}`
            )
        );

        bloco.appendChild(

            criarElemento(

                "p",

                "resposta-revisao",

                respostaDescritiva(pergunta)
            )
        );

        const editar = criarElemento(

            "button",

            "btn btn-secondary",

            "Editar resposta"
        );

        editar.type = "button";

        editar.addEventListener("click", () => {

            executarOperacao(async () => {

                await navegar(

                    Math.floor(indice / porTela) + 1
                );
            });
        });

        bloco.appendChild(editar);

        containerPerguntas.appendChild(bloco);
    });

    btnVoltar.disabled = false;

    btnAvancar.textContent =

        "Finalizar conversa";

    atualizarProgresso();
}


// ==========================================
// FINALIZAR CONVERSA
// ==========================================

async function finalizarConversa() {

    const faltante = validarPerguntas(perguntas);

    if (faltante) {

        const indice = perguntas.indexOf(faltante);

        await navegar(

            Math.floor(indice / porTela) + 1
        );

        exibirMensagem(

            `A pergunta ${faltante.numero} é obrigatória.`,

            true
        );

        return;
    }

    const confirmado = window.confirm(

        "Deseja finalizar esta conversa? As respostas não poderão ser alteradas posteriormente."
    );

    if (!confirmado) {

        return;
    }

    await salvarPendentes();

    await requisicao(

        `/conversas/api/${idConversa}/finalizar`,

        "POST"
    );

    finalizado = true;

    const idColaborador = String(
        dados.colaborador?.id_colaborador ??
        dados.colaborador?.id ??
        dados.id_colaborador ?? ""
    );

    window.location.replace(
        /^[1-9]\d*$/.test(idColaborador)
            ? `/conversas/${idColaborador}/acompanhamento/${idConversa}`
            : "/conversas/"
    );
}


// ==========================================
// CONTROLE DE OPERACOES
// ==========================================

async function executarOperacao(operacao) {

    if (ocupado || finalizado) {

        return;
    }

    ocupado = true;

    limparMensagem();

    const controles = [

        ...document.querySelectorAll(

            "#perguntas input, #perguntas textarea, #perguntas button, .navegacao-questionario button"
        )
    ];

    controles.forEach(controle => {

        controle.disabled = true;
    });

    try {

        await operacao();

    } catch (erro) {

        exibirMensagem(

            erro.message,

            true
        );

        statusSalvamento.textContent = pendentes.size

            ? "Existem alterações ainda não salvas."

            : "Nenhuma alteração pendente de salvamento.";

    } finally {

        ocupado = false;

        if (!finalizado) {

            document.querySelectorAll(

                "#perguntas input, #perguntas textarea, #perguntas button, .navegacao-questionario button"

            ).forEach(controle => {

                controle.disabled = false;
            });

            btnVoltar.disabled =

                paginaAtual === 1 && !revisando;
        }
    }
}


// ==========================================
// BOTAO AVANCAR
// ==========================================

btnAvancar.addEventListener("click", () => {

    executarOperacao(async () => {

        if (revisando) {

            await finalizarConversa();

            return;
        }

        const faltante = validarPerguntas(

            perguntasDaPagina()
        );

        if (faltante) {

            exibirMensagem(

                `Responda à pergunta obrigatória ${faltante.numero} antes de avançar.`,

                true
            );

            return;
        }

        if (paginaAtual === totalPaginas) {

            await salvarPendentes();

            renderizarRevisao();

            return;
        }

        await navegar(paginaAtual + 1);
    });
});


// ==========================================
// BOTAO ANTERIOR
// ==========================================

btnVoltar.addEventListener("click", () => {

    executarOperacao(async () => {

        if (revisando) {

            renderizarPagina();

            return;
        }

        await navegar(paginaAtual - 1);
    });
});


// ==========================================
// SALVAR E SAIR
// ==========================================

btnSalvarSair.addEventListener("click", () => {

    executarOperacao(async () => {

        await salvarPendentes();

        window.location.replace("/conversas/");
    });
});


// ==========================================
// PROTEGER ALTERACOES NAO SALVAS
// ==========================================

window.addEventListener("beforeunload", evento => {

    if (pendentes.size && !finalizado) {

        evento.preventDefault();

        evento.returnValue = "";
    }
});


// ==========================================
// INICIALIZACAO
// ==========================================

renderizarPagina();
