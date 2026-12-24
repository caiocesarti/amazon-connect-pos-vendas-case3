"""NLU determinística que emula o reconhecimento de intenções e slots do Amazon Lex V2.

Não pretende replicar o modelo estatístico do Lex: mapeia as mesmas intenções e slots definidos
em `lex/bot-export.json` com regras transparentes e testáveis, suficientes para exercitar a
Lambda de fulfillment de ponta a ponta no modo simulação.
"""

from __future__ import annotations

import re

from assistencia import carregar_dataset_local, normalizar_categoria, normalizar_cidade, remover_acentos

INTENCOES_SUPORTADAS: frozenset[str] = frozenset(
    {
        "AcionarGarantiaDefeito",
        "LocalizarAssistenciaTecnica",
        "SolicitarTrocaDevolucao",
        "FalarComAtendente",
        "FallbackIntent",
    }
)

SLOTS_OBRIGATORIOS: dict[str, tuple[str, ...]] = {
    "AcionarGarantiaDefeito": ("ModeloProduto", "NumeroSerie", "NumeroNotaFiscal", "DescricaoDefeito"),
    "LocalizarAssistenciaTecnica": ("CepOuCidade",),
    "SolicitarTrocaDevolucao": ("NumeroNotaFiscal", "ModeloProduto", "MotivoSolicitacao"),
    "FalarComAtendente": (),
    "FallbackIntent": (),
}

SLOTS_CONHECIDOS: frozenset[str] = frozenset(
    {slot for slots in SLOTS_OBRIGATORIOS.values() for slot in slots} | {"CategoriaProduto"}
)

_RE_ATENDENTE = re.compile(r"\b(atendente|humano|pessoa|especialista|operador|falar com alguem)\b")
_RE_TROCA = re.compile(r"\b(troca|trocar|devolv\w*|devolucao|arrependi\w*|reembolso|estorno|desisti)\b")
_RE_GARANTIA = re.compile(
    r"\b(defeito|garantia|parou|quebrou|pifou|estragou|nao liga|nao gela|nao centrifuga|"
    r"nao esquenta|nao funciona|barulho|vazando agua)\b"
)
_RE_SERIE = re.compile(r"\bel[\s-]?[a-z]{3}[\s-]?\d{4}[\s-]?\d{4}\b")
_RE_ASSISTENCIA = re.compile(r"\b(assistencia|autorizada|posto|tecnico|oficina|endereco|conserto)\b")
_RE_CEP = re.compile(r"\b\d{5}[\s.-]?\d{3}\b")

_DEFEITOS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"parou de funcionar|nao funciona|pifou"), "Parou de funcionar"),
    (re.compile(r"nao liga"), "Não liga"),
    (re.compile(r"nao gela|nao esfria"), "Não gela"),
    (re.compile(r"nao centrifuga"), "Não centrifuga"),
    (re.compile(r"nao esquenta"), "Não esquenta"),
    (re.compile(r"barulho"), "Barulho anormal"),
    (re.compile(r"vazando agua"), "Vazamento de água"),
)

_MOTIVOS_TROCA: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"arrependi\w*|desisti|nao gostei"), "Arrependimento 7 dias"),
    (re.compile(r"avaria\w*|chegou quebrad\w*|amassad\w*|riscad\w*"), "Produto avariado na entrega"),
    (re.compile(r"defeito|nao funciona|parou"), "Defeito de fabricação"),
)

_ROTULO_CATEGORIA: dict[str, str] = {
    "LAVADORA": "Lavadora",
    "GELADEIRA": "Geladeira",
    "MICROONDAS": "Micro-ondas",
    "FOGAO": "Fogão",
    "AR_CONDICIONADO": "Ar-condicionado",
}


def _cidades_atendidas() -> dict[str, str]:
    """Mapa `cidade_normalizada -> nome oficial` a partir do dataset de assistências."""
    dados = carregar_dataset_local()
    return {
        remover_acentos(u.get("cidade", "")): str(u.get("cidade", ""))
        for u in dados.get("assistencias_tecnicas", [])
        if u.get("cidade")
    }


def detectar_cidade(texto: str) -> str | None:
    """Encontra uma cidade atendida mencionada na frase (com sinônimos como 'sampa', 'bh')."""
    norm = remover_acentos(texto)
    cidades = _cidades_atendidas()
    for cid_norm in sorted(cidades, key=len, reverse=True):
        if re.search(rf"\b{re.escape(cid_norm)}\b", norm):
            return cidades[cid_norm]
    candidata = normalizar_cidade(texto)
    return cidades.get(candidata)


def classificar_intencao(texto: str) -> str:
    """Classifica a intenção principal da frase (prioridade: humano > troca > garantia > assistência)."""
    norm = remover_acentos(texto)
    if _RE_ATENDENTE.search(norm):
        return "FalarComAtendente"
    if _RE_TROCA.search(norm):
        return "SolicitarTrocaDevolucao"
    if _RE_GARANTIA.search(norm) or _RE_SERIE.search(norm):
        return "AcionarGarantiaDefeito"
    if _RE_ASSISTENCIA.search(norm) or _RE_CEP.search(norm) or detectar_cidade(texto):
        return "LocalizarAssistenciaTecnica"
    return "FallbackIntent"


def _primeiro_rotulo(norm: str, regras: tuple[tuple[re.Pattern[str], str], ...]) -> str | None:
    for padrao, rotulo in regras:
        if padrao.search(norm):
            return rotulo
    return None


def extrair_slots(intent: str, texto: str) -> dict[str, str]:
    """Extrai slots presentes na frase, como o Lex faz com *slot values* embutidos em utterances.

    NF, número de série e CEP também são extraídos pela própria Lambda a partir do
    `inputTranscript`; aqui ficam apenas os slots que dependem do NLU.
    """
    norm = remover_acentos(texto)
    slots: dict[str, str] = {}
    categoria = normalizar_categoria(texto)

    if intent == "AcionarGarantiaDefeito":
        if categoria:
            slots["ModeloProduto"] = _ROTULO_CATEGORIA[categoria]
        defeito = _primeiro_rotulo(norm, _DEFEITOS)
        if defeito:
            slots["DescricaoDefeito"] = defeito
    elif intent == "SolicitarTrocaDevolucao":
        if categoria:
            slots["ModeloProduto"] = _ROTULO_CATEGORIA[categoria]
        motivo = _primeiro_rotulo(norm, _MOTIVOS_TROCA)
        if motivo:
            slots["MotivoSolicitacao"] = motivo
    elif intent == "LocalizarAssistenciaTecnica":
        if categoria:
            slots["CategoriaProduto"] = categoria
        if not _RE_CEP.search(norm):
            cidade = detectar_cidade(texto)
            if cidade:
                slots["CepOuCidade"] = cidade
    return slots
