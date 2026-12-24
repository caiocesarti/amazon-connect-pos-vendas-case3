"""Simulador do Amazon Lex V2 + Contact Flow para o modo demonstração (pós-teardown da AWS).

O laboratório real (Amazon Connect, Lex V2, Lambda, DynamoDB, Q in Connect) foi desprovisionado
para manter custo zero. Este pacote substitui **somente** as peças gerenciadas que não podem ser
executadas fora da AWS (NLU do Lex e orquestração do Contact Flow) e invoca o **mesmo**
`lambda_handler` de produção com eventos no contrato oficial do Lex V2.
"""
